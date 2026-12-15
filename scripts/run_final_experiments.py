"""Run the reproducible final study for INF444's 0-1 knapsack project.

The three heuristics share each generated instance, solver seeds and a strict
candidate-evaluation budget. Dynamic Programming is run once per instance as
the exact reference. Outputs are written under results/final_study/.
"""
from __future__ import annotations

import csv
import json
import statistics
import sys
import tracemalloc
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib.pyplot as plt

from algorithms.dynamic_programming import dynamic_programming, exact_cells
from algorithms.genetic_algorithm import genetic_algorithm
from algorithms.hill_climbing import hill_climbing
from algorithms.simulated_annealing import simulated_annealing
from benchmark import (
    environment_metadata,
    export_benchmark_csv,
    generate_problem_suite,
    run_benchmark_suite,
    save_benchmark_plots,
    summarize_benchmark_rows,
)

OUT = ROOT / "results" / "final_study"
ITEM_COUNTS = (20, 50, 100, 150)
CAPACITY_RATIOS = (0.3, 0.5, 0.7)
INSTANCES_PER_SETTING = 3
GENERATOR_SEED = 20261214
SOLVER_SEEDS = (11, 22, 33)
MAX_EVALUATIONS = 1_000

ALGORITHMS = {
    "Hill Climbing": hill_climbing,
    "Simulated Annealing": simulated_annealing,
    "Genetic Algorithm": genetic_algorithm,
}

# The SA stopping threshold is intentionally low enough that the cooling
# schedule does not terminate before the shared 1,000-evaluation budget.
PARAMETERS = {
    "Hill Climbing": {},
    "Simulated Annealing": {
        "initial_temperature": 10.0,
        "cooling_rate": 0.993,
        "cooling_schedule": "geometric",
        "stopping_temperature": 1e-9,
    },
    "Genetic Algorithm": {
        "population_size": 40,
        "crossover_rate": 0.8,
        "mutation_rate": "1/n",  # resolved per instance below
        "tournament_size": 3,
        "elitism": 1,
    },
}


def write_rows(rows: list[dict[str, Any]], path: Path) -> None:
    if not rows:
        raise ValueError(f"No rows to write: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def quantile_iqr(values: list[float]) -> tuple[float, float, float]:
    if len(values) <= 1:
        return values[0], values[0], 0.0
    q1, _, q3 = statistics.quantiles(values, n=4, method="inclusive")
    return q1, q3, q3 - q1


def aggregate_condition_rows(
    heuristic_rows: list[dict[str, Any]], dp_rows: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    groups: dict[tuple[int, float, str], list[dict[str, Any]]] = defaultdict(list)
    for row in heuristic_rows:
        groups[(row["item_count"], row["nominal_capacity_ratio"], row["algorithm"])].append(row)

    dp_groups: dict[tuple[int, float], list[dict[str, Any]]] = defaultdict(list)
    for row in dp_rows:
        dp_groups[(row["item_count"], row["nominal_capacity_ratio"])].append(row)

    output: list[dict[str, Any]] = []
    for (n, ratio, algorithm), group in sorted(groups.items()):
        gaps = [float(r["optimality_gap_percent"]) for r in group]
        qualities = [float(r["solution_quality_percent"]) for r in group]
        times = [float(r["elapsed_seconds"]) * 1000 for r in group]
        memories = [float(r["peak_memory_bytes"]) for r in group if r["peak_memory_bytes"] is not None]
        infeasible = [float(r["infeasible_rate"]) for r in group]
        evals = [int(r["evaluations"]) for r in group]
        q1, q3, iqr = quantile_iqr(gaps)
        output.append({
            "item_count": n,
            "nominal_capacity_ratio": ratio,
            "algorithm": algorithm,
            "runs": len(group),
            "mean_solution_quality_percent": statistics.mean(qualities),
            "median_solution_quality_percent": statistics.median(qualities),
            "mean_optimality_gap_percent": statistics.mean(gaps),
            "median_optimality_gap_percent": statistics.median(gaps),
            "gap_q1_percent": q1,
            "gap_q3_percent": q3,
            "gap_iqr_percent": iqr,
            "gap_std_percent": statistics.stdev(gaps) if len(gaps) > 1 else 0.0,
            "exact_optimum_rate_percent": 100.0 * sum(g == 0 for g in gaps) / len(gaps),
            "mean_runtime_ms": statistics.mean(times),
            "median_runtime_ms": statistics.median(times),
            "memory_sample_runs": len(memories),
            "mean_peak_python_bytes": statistics.mean(memories) if memories else None,
            "median_peak_python_bytes": statistics.median(memories) if memories else None,
            "mean_infeasible_evaluation_rate": statistics.mean(infeasible),
            "mean_evaluations": statistics.mean(evals),
            "min_evaluations": min(evals),
            "max_evaluations": max(evals),
            "reference": "heuristic; compared against exact DP optimum",
        })

    # Add DP as the exact reference; its one run per problem is not pooled with
    # heuristic random-seed repetitions.
    for (n, ratio), group in sorted(dp_groups.items()):
        times = [float(r["dp_elapsed_seconds"]) * 1000 for r in group]
        memories = [float(r["peak_memory_bytes"]) for r in group]
        output.append({
            "item_count": n,
            "nominal_capacity_ratio": ratio,
            "algorithm": "Dynamic Programming (reference)",
            "runs": len(group),
            "mean_solution_quality_percent": 100.0,
            "median_solution_quality_percent": 100.0,
            "mean_optimality_gap_percent": 0.0,
            "median_optimality_gap_percent": 0.0,
            "gap_q1_percent": 0.0,
            "gap_q3_percent": 0.0,
            "gap_iqr_percent": 0.0,
            "gap_std_percent": 0.0,
            "exact_optimum_rate_percent": 100.0,
            "mean_runtime_ms": statistics.mean(times),
            "median_runtime_ms": statistics.median(times),
            "memory_sample_runs": len(memories),
            "mean_peak_python_bytes": statistics.mean(memories),
            "median_peak_python_bytes": statistics.median(memories),
            "mean_infeasible_evaluation_rate": 0.0,
            "mean_evaluations": None,
            "min_evaluations": None,
            "max_evaluations": None,
            "reference": "exact dynamic programming; not budget-matched heuristic",
        })
    return output


def write_condition_plots(rows: list[dict[str, Any]]) -> list[Path]:
    created: list[Path] = []
    metrics = [
        ("mean_optimality_gap_percent", "Mean optimality gap (%)", "gap_by_size_and_capacity.png"),
        ("mean_solution_quality_percent", "Mean solution quality (%)", "quality_by_size_and_capacity.png"),
        ("median_runtime_ms", "Median runtime (ms)", "runtime_by_size_and_capacity.png"),
        ("median_peak_python_bytes", "Median peak Python allocation (bytes)", "memory_by_size_and_capacity.png"),
        ("mean_infeasible_evaluation_rate", "Mean infeasible evaluation rate", "infeasible_rate_by_size_and_capacity.png"),
    ]
    algorithms = [
        "Hill Climbing", "Simulated Annealing", "Genetic Algorithm",
        "Dynamic Programming (reference)",
    ]
    for metric, ylabel, filename in metrics:
        fig, axes = plt.subplots(1, 3, figsize=(16, 4.8), sharex=True)
        for ax, ratio in zip(axes, CAPACITY_RATIOS):
            subset = [r for r in rows if r["nominal_capacity_ratio"] == ratio]
            for algorithm in algorithms:
                points = sorted(
                    (r["item_count"], r[metric])
                    for r in subset
                    if r["algorithm"] == algorithm and r[metric] is not None
                )
                if points:
                    ax.plot(
                        [p[0] for p in points], [p[1] for p in points],
                        marker="o", label=algorithm,
                    )
            ax.set_title(f"Capacity ratio = {ratio:.1f}")
            ax.set_xlabel("Number of items")
            ax.grid(True, alpha=0.25)
        axes[0].set_ylabel(ylabel)
        axes[-1].legend(loc="best", fontsize=8)
        fig.suptitle(ylabel + " by problem size")
        fig.tight_layout()
        path = OUT / "plots" / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, dpi=180)
        plt.close(fig)
        created.append(path)

    # Average normalized best-so-far history across instances and solver seeds.
    checkpoints = list(range(0, MAX_EVALUATIONS + 1, 50))
    for selected_sizes in ((20, 50, 100), (50, 100, 150)):
        fig, axes = plt.subplots(1, len(selected_sizes), figsize=(15, 4.5), sharey=True)
        if len(selected_sizes) == 1:
            axes = [axes]
        for ax, n in zip(axes, selected_sizes):
            filtered = [r for r in convergence_rows if r["item_count"] == n]
            for algorithm in ("Hill Climbing", "Simulated Annealing", "Genetic Algorithm"):
                means = []
                for checkpoint in checkpoints:
                    values = [
                        r["quality_percent"] for r in filtered
                        if r["algorithm"] == algorithm and r["checkpoint"] == checkpoint
                    ]
                    means.append(statistics.mean(values) if values else float("nan"))
                ax.plot(checkpoints, means, marker=None, label=algorithm)
            ax.set_title(f"{n} items")
            ax.set_xlabel("Evaluated candidates")
            ax.grid(True, alpha=0.25)
        axes[0].set_ylabel("Best-so-far solution quality (% of DP optimum)")
        axes[-1].legend(fontsize=8, loc="best")
        fig.suptitle("Optimization progress under a 1,000-evaluation budget")
        fig.tight_layout()
        path = OUT / "plots" / f"convergence_sizes_{selected_sizes[0]}_{selected_sizes[-1]}.png"
        fig.savefig(path, dpi=180)
        plt.close(fig)
        created.append(path)
    return created


def build_convergence_rows(raw_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    checkpoints = list(range(0, MAX_EVALUATIONS + 1, 50))
    output: list[dict[str, Any]] = []
    for row in raw_rows:
        optimum = row["optimal_value"]
        history = row["best_value_history"]
        if isinstance(history, str):
            history = json.loads(history)
        normalized_history = [(int(pair[0]), int(pair[1])) for pair in history]
        cursor = 0
        best_value = 0
        for checkpoint in checkpoints:
            while cursor < len(normalized_history) and normalized_history[cursor][0] <= checkpoint:
                best_value = normalized_history[cursor][1]
                cursor += 1
            output.append({
                "instance_id": row["instance_id"],
                "item_count": row["item_count"],
                "nominal_capacity_ratio": row["nominal_capacity_ratio"],
                "algorithm": row["algorithm"],
                "run": row["run"],
                "seed": row["seed"],
                "checkpoint": checkpoint,
                "best_value": best_value,
                "optimal_value": optimum,
                "quality_percent": (100.0 * best_value / optimum) if optimum else 100.0,
            })
    return output



def run_ga_parameter_pilot() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Compare three GA configurations on a separate small pilot matrix."""
    pilot_sizes = (20, 100, 250)
    pilot_ratios = (0.3, 0.5, 0.7)
    pilot_seed = 20261213
    pilot_seeds = (11, 22, 33, 44, 55)
    pilot_problems, pilot_instance_seeds = generate_problem_suite(
        pilot_sizes, pilot_ratios, 2, seed=pilot_seed
    )
    configurations = {
        "balanced_default": {
            "population_size": 40, "crossover_rate": 0.8,
            "tournament_size": 3, "elitism": 1, "mutation_factor": 1.0,
        },
        "explorative": {
            "population_size": 60, "crossover_rate": 0.85,
            "tournament_size": 3, "elitism": 2, "mutation_factor": 2.0,
        },
        "exploitative": {
            "population_size": 30, "crossover_rate": 0.9,
            "tournament_size": 4, "elitism": 1, "mutation_factor": 0.5,
        },
    }
    pilot_rows: list[dict[str, Any]] = []
    for instance_id, problem in pilot_problems.items():
        optimum = dynamic_programming(problem).total_value
        for configuration, values in configurations.items():
            parameters = {
                "population_size": values["population_size"],
                "crossover_rate": values["crossover_rate"],
                "mutation_rate": values["mutation_factor"] / problem.item_count,
                "tournament_size": values["tournament_size"],
                "elitism": values["elitism"],
            }
            rows = run_benchmark_suite(
                {instance_id: problem},
                {"Genetic Algorithm": genetic_algorithm},
                max_evaluations=MAX_EVALUATIONS,
                seeds=pilot_seeds,
                algorithm_parameters={"Genetic Algorithm": parameters},
                optimal_values={instance_id: optimum},
                instance_seeds={instance_id: pilot_instance_seeds[instance_id]},
                measure_memory=False,
            )
            for row in rows:
                row["configuration"] = configuration
                row["mutation_factor_over_n"] = values["mutation_factor"]
                row["nominal_capacity_ratio"] = float(
                    instance_id.split("_cap", 1)[1].split("_case", 1)[0].replace("p", ".")
                )
                row["item_count"] = problem.item_count
                pilot_rows.append(row)

    pilot_summary: list[dict[str, Any]] = []
    for configuration in configurations:
        group = [r for r in pilot_rows if r["configuration"] == configuration]
        gaps = [float(r["optimality_gap_percent"]) for r in group]
        pilot_summary.append({
            "configuration": configuration,
            "runs": len(group),
            "problem_instances": len(pilot_problems),
            "mean_optimality_gap_percent": statistics.mean(gaps),
            "median_optimality_gap_percent": statistics.median(gaps),
            "gap_std_percent": statistics.stdev(gaps),
            "exact_optimum_rate_percent": 100.0 * sum(g == 0 for g in gaps) / len(gaps),
            "mean_runtime_ms": statistics.mean(float(r["elapsed_seconds"]) * 1000 for r in group),
        })
    return pilot_rows, pilot_summary


def main() -> None:
    global convergence_rows
    OUT.mkdir(parents=True, exist_ok=True)

    pilot_rows, pilot_summary = run_ga_parameter_pilot()
    export_benchmark_csv(pilot_rows, OUT / "ga_parameter_pilot_raw.csv")
    write_rows(pilot_summary, OUT / "ga_parameter_pilot_summary.csv")

    problems, instance_seeds = generate_problem_suite(
        ITEM_COUNTS,
        CAPACITY_RATIOS,
        INSTANCES_PER_SETTING,
        GENERATOR_SEED,
    )

    # Resolve the GA's default 1/n mutation rate for each instance so the
    # exact configuration is recorded in every raw benchmark row.
    raw_rows: list[dict[str, Any]] = []
    dp_rows: list[dict[str, Any]] = []
    optima: dict[str, int] = {}
    nominal_ratios = {
        instance_id: float(instance_id.split("_cap", 1)[1].split("_case", 1)[0].replace("p", "."))
        for instance_id in problems
    }

    for instance_id, problem in problems.items():
        if exact_cells(problem) > 1_000_000:
            raise RuntimeError(
                f"DP cell limit exceeded unexpectedly for {instance_id}: {exact_cells(problem)}"
            )
        # Measure DP time without instrumentation, then replay once for memory.
        dp_result = dynamic_programming(problem)
        tracemalloc.start()
        try:
            dp_memory_result = dynamic_programming(problem)
            _, dp_peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        dp_result.validate_for(problem)
        dp_memory_result.validate_for(problem)
        if dp_memory_result.total_value != dp_result.total_value:
            raise RuntimeError(f"DP replay was not deterministic for {instance_id}.")
        optima[instance_id] = dp_result.total_value
        dp_rows.append({
            "source": "exact_reference",
            "instance_id": instance_id,
            "instance_seed": instance_seeds[instance_id],
            "item_count": problem.item_count,
            "nominal_capacity_ratio": nominal_ratios[instance_id],
            "actual_capacity_ratio": problem.capacity / sum(problem.weights),
            "capacity": problem.capacity,
            "dp_optimal_value": dp_result.total_value,
            "dp_total_weight": dp_result.total_weight,
            "dp_elapsed_seconds": dp_result.elapsed_seconds,
            "peak_memory_bytes": max(0, dp_peak),
            "memory_sampled": True,
            "dp_table_cells": exact_cells(problem),
            "dp_evaluations": 0,
        })

    for instance_id, problem in problems.items():
        parameters = {name: dict(values) for name, values in PARAMETERS.items()}
        parameters["Genetic Algorithm"]["mutation_rate"] = 1.0 / problem.item_count
        rows = run_benchmark_suite(
            {instance_id: problem},
            ALGORITHMS,
            max_evaluations=MAX_EVALUATIONS,
            seeds=SOLVER_SEEDS,
            algorithm_parameters=parameters,
            optimal_values={instance_id: optima[instance_id]},
            instance_seeds={instance_id: instance_seeds[instance_id]},
            measure_memory=False,
        )
        for row in rows:
            row["nominal_capacity_ratio"] = nominal_ratios[instance_id]
            row["solution_quality_percent"] = (
                100.0 if row["optimal_value"] == 0
                else 100.0 - float(row["optimality_gap_percent"])
            )
            row["memory_sampled"] = False
            row["memory_measurement"] = "not sampled"
            raw_rows.append(row)

    # One deterministic traced replay per instance/algorithm (seed 11). Other
    # seeds remain untraced so the primary timing comparison stays lightweight.
    raw_index = {
        (r["instance_id"], r["algorithm"], r["seed"]): r for r in raw_rows
    }
    for instance_id, problem in problems.items():
        parameters = {name: dict(values) for name, values in PARAMETERS.items()}
        parameters["Genetic Algorithm"]["mutation_rate"] = 1.0 / problem.item_count
        for algorithm_name, solver in ALGORITHMS.items():
            tracemalloc.start()
            try:
                memory_result = solver(
                    problem, MAX_EVALUATIONS, seed=SOLVER_SEEDS[0],
                    **parameters[algorithm_name],
                )
                _, peak_bytes = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            memory_result.validate_for(problem)
            measured = raw_index[(instance_id, algorithm_name, SOLVER_SEEDS[0])]
            if memory_result.total_value != measured["total_value"]:
                raise RuntimeError(
                    f"Memory replay changed {algorithm_name}'s result on {instance_id}."
                )
            measured["peak_memory_bytes"] = max(0, peak_bytes)
            measured["memory_sampled"] = True
            measured["memory_measurement"] = "tracemalloc replay, seed 11"

    # Persist the costly raw data before aggregation so it remains available
    # even if a later chart or summary step fails.
    export_benchmark_csv(raw_rows, OUT / "raw_heuristic_runs.csv")
    export_benchmark_csv(dp_rows, OUT / "dynamic_programming_reference.csv")

    instance_summaries = summarize_benchmark_rows(raw_rows)
    condition_summaries = aggregate_condition_rows(raw_rows, dp_rows)
    convergence = build_convergence_rows(raw_rows)
    convergence_rows = convergence

    export_benchmark_csv(raw_rows, OUT / "raw_heuristic_runs.csv")
    export_benchmark_csv(instance_summaries, OUT / "instance_seed_summaries.csv")
    export_benchmark_csv(dp_rows, OUT / "dynamic_programming_reference.csv")
    write_rows(condition_summaries, OUT / "comparison_by_size_and_capacity.csv")
    write_rows(convergence, OUT / "convergence_checkpoints.csv")

    created_plots = write_condition_plots(condition_summaries)
    # Built-in plots provide the project-level per-instance metric views too.
    created_plots.extend(save_benchmark_plots(raw_rows, OUT / "plots" / "per_instance"))

    metadata = {
        "study_type": "final_experiment",
        "generator_seed": GENERATOR_SEED,
        "item_counts": ITEM_COUNTS,
        "nominal_capacity_ratios": CAPACITY_RATIOS,
        "instances_per_setting": INSTANCES_PER_SETTING,
        "problem_instance_count": len(problems),
        "solver_seeds": SOLVER_SEEDS,
        "max_evaluations": MAX_EVALUATIONS,
        "expected_heuristic_rows": len(problems) * len(ALGORITHMS) * len(SOLVER_SEEDS),
        "actual_heuristic_rows": len(raw_rows),
        "dp_reference_rows": len(dp_rows),
        "all_dp_exact": True,
        "ga_parameter_pilot_summary": pilot_summary,
        "algorithm_parameters": PARAMETERS,
        "resolved_ga_mutation_rate": "1 / item_count per instance",
        "environment": environment_metadata(),
        "plots": [str(path.relative_to(ROOT)) for path in created_plots],
        "notes": [
            "All three heuristics use the same 1,000-candidate evaluation budget and solver seeds.",
            "SA uses geometric cooling_rate=0.993 and stopping_temperature=1e-9 so the budget is reached.",
            "Timing is measured in untraced runs; peak Python allocation is measured by deterministic replay.",
            "Dynamic Programming is an exact reference, not a candidate-budget-matched heuristic.",
            "Memory numbers are Python traced allocations, not total process resident memory.",
            "Problem generator uses integer weights in [1,20] and values in [1,30].",
        ],
    }
    (OUT / "study_metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    readme = f"""# Final benchmark study\n\nThis folder contains real experiment outputs (`source=experiment`) from the integrated project. It does not contain the UI's mock rows or the earlier smoke-test results.\n\n## Design\n\n- Item counts: {ITEM_COUNTS}\n- Nominal capacity ratios: {CAPACITY_RATIOS}\n- Independent generated instances per setting: {INSTANCES_PER_SETTING}\n- Problem generator seed: {GENERATOR_SEED}\n- Solver seeds: {SOLVER_SEEDS}\n- Heuristic evaluation budget: {MAX_EVALUATIONS} candidate submissions per run\n- Heuristics: Hill Climbing, Simulated Annealing, Genetic Algorithm\n- Exact reference: Dynamic Programming, once per instance\n\nTotal: {len(problems)} problem instances, {len(raw_rows)} heuristic runs and {len(dp_rows)} exact DP reference runs.\n\n## GA parameter choice\n\nA separate pilot compared three GA settings on 18 pilot instances, five solver seeds and the same 1,000-evaluation budget. See `ga_parameter_pilot_summary.csv` for the measured result; the raw per-run data is in `ga_parameter_pilot_raw.csv`. The selected setting is balanced-default (population 40, crossover 0.8, mutation 1/n, tournament 3, elitism 1). This pilot is retained separately from the final comparison.\n\n## Fairness and measurement\n\nThe three heuristics receive the same generated instances, solver seeds and maximum candidate-evaluation budget. SA uses geometric cooling with initial temperature 10, cooling rate 0.993 and stopping temperature 1e-9 to ensure it does not terminate early. Timing comes from untraced runs. Peak memory is Python `tracemalloc` peak allocation from one separate deterministic replay at seed 11 per instance and algorithm; other raw run rows have no memory sample. This is not whole-process RSS. DP runs once per instance and serves as the exact quality reference; its runtime and traced allocation are reported separately and are not treated as a budget-matched heuristic.\n\n## Files\n\n- `raw_heuristic_runs.csv`: individual seeded heuristic runs and full best-value histories.\n- `instance_seed_summaries.csv`: per-instance medians and IQR across solver seeds.\n- `dynamic_programming_reference.csv`: exact optimum, DP runtime, memory and table size per instance.\n- `comparison_by_size_and_capacity.csv`: aggregate comparison by item count, capacity ratio and algorithm, including DP reference rows.\n- `convergence_checkpoints.csv`: best-so-far quality at every 50 evaluations.\n- `study_metadata.json`: seeds, parameters, environment and output manifest.\n- `plots/`: study charts.\n\nUse the raw CSV and metadata for reproducibility; do not report the earlier smoke-test table as final experimental evidence.\n"""
    (OUT / "README.md").write_text(readme, encoding="utf-8")

    print(json.dumps({
        "instances": len(problems),
        "heuristic_runs": len(raw_rows),
        "dp_runs": len(dp_rows),
        "instance_summaries": len(instance_summaries),
        "condition_summaries": len(condition_summaries),
        "convergence_rows": len(convergence),
        "plots": [str(path.relative_to(ROOT)) for path in created_plots],
        "out": str(OUT),
    }, indent=2))


# This variable is populated in main before plotting; declared here so static
# analysis sees the dependency used by write_condition_plots.
convergence_rows: list[dict[str, Any]] = []

if __name__ == "__main__":
    main()
