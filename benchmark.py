"""Benchmark helpers for reproducible comparisons of knapsack heuristics.

Mock rows are retained for the developing Streamlit interface. Real
experiments must use ``run_benchmark_suite`` and are labelled ``experiment``.
"""

from __future__ import annotations

import csv
import json
import os
import platform
import random
import sys
import tracemalloc
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict
from pathlib import Path
from statistics import mean, median, quantiles
from typing import Any

from core.models import AlgorithmResult, KnapsackProblem
from data.example import EXAMPLE_PROBLEM, MOCK_RESULTS

Solver = Callable[..., AlgorithmResult]


def environment_metadata() -> dict[str, Any]:
    """Return lightweight machine details to document experiment conditions."""
    return {
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "processor": platform.processor() or None,
        "logical_cpu_count": os.cpu_count(),
    }


def mock_benchmark_rows() -> list[dict[str, Any]]:
    """Return synthetic rows for UI development only; no solver is run."""
    rows = []
    for algorithm, result in MOCK_RESULTS.items():
        result.validate_for(EXAMPLE_PROBLEM)
        rows.append({"algorithm": algorithm, "source": "mock", **asdict(result)})
    return rows


def generate_problem_instance(
    item_count: int,
    capacity_ratio: float,
    seed: int,
    *,
    weight_range: tuple[int, int] = (1, 20),
    value_range: tuple[int, int] = (1, 30),
) -> KnapsackProblem:
    """Generate a reproducible positive-integer 0-1 knapsack instance.

    ``capacity_ratio`` is the fraction of the sum of all item weights used as
    the capacity. Typical experiment settings are 0.3, 0.5 and 0.7.
    """
    if type(item_count) is not int or item_count < 1:
        raise ValueError("item_count must be a positive integer.")
    if type(seed) is not int:
        raise ValueError("seed must be an integer.")
    if type(capacity_ratio) not in (int, float) or not 0 < capacity_ratio <= 1:
        raise ValueError("capacity_ratio must be greater than 0 and at most 1.")
    for name, bounds in (("weight_range", weight_range), ("value_range", value_range)):
        if (
            not isinstance(bounds, tuple)
            or len(bounds) != 2
            or any(type(x) is not int for x in bounds)
            or bounds[0] < 1
            or bounds[0] > bounds[1]
        ):
            raise ValueError(f"{name} must be a (positive_minimum, maximum) tuple.")

    rng = random.Random(seed)
    weights = tuple(rng.randint(*weight_range) for _ in range(item_count))
    values = tuple(rng.randint(*value_range) for _ in range(item_count))
    capacity = max(1, int(round(sum(weights) * float(capacity_ratio))))
    return KnapsackProblem(weights, values, capacity)


def generate_problem_suite(
    item_counts: Sequence[int],
    capacity_ratios: Sequence[float],
    instances_per_setting: int,
    seed: int,
    *,
    weight_range: tuple[int, int] = (1, 20),
    value_range: tuple[int, int] = (1, 30),
) -> tuple[dict[str, KnapsackProblem], dict[str, int]]:
    """Create a reproducible matrix of problem sizes and capacity ratios.

    Returns both the instances and their generation seeds so the exact
    benchmark inputs can be reproduced later.
    """
    if not item_counts or any(type(n) is not int or n < 1 for n in item_counts):
        raise ValueError("item_counts must be a nonempty sequence of positive integers.")
    if not capacity_ratios or any(
        type(ratio) not in (int, float) or not 0 < ratio <= 1
        for ratio in capacity_ratios
    ):
        raise ValueError("capacity_ratios must be a nonempty sequence in (0, 1].")
    if type(instances_per_setting) is not int or instances_per_setting < 1:
        raise ValueError("instances_per_setting must be a positive integer.")
    if type(seed) is not int:
        raise ValueError("seed must be an integer.")

    seed_generator = random.Random(seed)
    problems: dict[str, KnapsackProblem] = {}
    generation_seeds: dict[str, int] = {}
    for item_count in item_counts:
        for ratio in capacity_ratios:
            ratio_label = str(float(ratio)).replace(".", "p")
            for replicate in range(1, instances_per_setting + 1):
                instance_id = f"n{item_count}_cap{ratio_label}_case{replicate}"
                instance_seed = seed_generator.randrange(0, 2**32)
                problems[instance_id] = generate_problem_instance(
                    item_count,
                    float(ratio),
                    instance_seed,
                    weight_range=weight_range,
                    value_range=value_range,
                )
                generation_seeds[instance_id] = instance_seed
    return problems, generation_seeds


def run_benchmark_suite(
    problems: Mapping[str, KnapsackProblem],
    algorithms: Mapping[str, Solver],
    *,
    max_evaluations: int,
    seeds: Sequence[int],
    algorithm_parameters: Mapping[str, Mapping[str, object]] | None = None,
    optimal_values: Mapping[str, int] | None = None,
    instance_seeds: Mapping[str, int] | None = None,
    measure_memory: bool = True,
) -> list[dict[str, Any]]:
    """Run comparable repeated experiments on shared instances and budgets.

    Every heuristic receives the same problem instances, evaluation budget,
    and solver-seed list. Per-algorithm parameters are recorded in every row.
    Timings are collected from an untraced run. When requested, peak Python
    allocation is measured in a second deterministic replay with the same seed
    so memory instrumentation does not distort the runtime measurement.
    ``optimal_values`` should contain verified Dynamic Programming optima for
    instances where DP is feasible; omitted values produce a ``None`` gap.
    """
    if type(max_evaluations) is not int or max_evaluations < 0:
        raise ValueError("max_evaluations must be a nonnegative integer.")
    if not problems:
        raise ValueError("At least one problem instance is required.")
    if not algorithms:
        raise ValueError("At least one algorithm is required.")
    if not seeds or any(type(seed) is not int for seed in seeds):
        raise ValueError("seeds must be a nonempty sequence of integers.")

    parameters_by_algorithm = algorithm_parameters or {}
    known_names = set(algorithms)
    unknown_parameter_names = set(parameters_by_algorithm) - known_names
    if unknown_parameter_names:
        raise ValueError(
            "Parameters supplied for unknown algorithm(s): "
            + ", ".join(sorted(unknown_parameter_names))
        )

    rows: list[dict[str, Any]] = []
    machine_details = environment_metadata()
    for instance_id, problem in problems.items():
        optimum = (optimal_values or {}).get(instance_id)
        if optimum is not None and (type(optimum) is not int or optimum < 0):
            raise ValueError("Optimal values must be nonnegative integers.")

        for algorithm_name, solver in algorithms.items():
            parameters = dict(parameters_by_algorithm.get(algorithm_name, {}))
            if parameters.get("on_step") is not None:
                raise ValueError("Disable on_step tracing for benchmark timing.")
            for run_index, solver_seed in enumerate(seeds, start=1):
                # Keep timing independent from tracemalloc instrumentation.
                result = solver(
                    problem,
                    max_evaluations,
                    seed=solver_seed,
                    **parameters,
                )
                if not isinstance(result, AlgorithmResult):
                    raise TypeError(f"{algorithm_name} did not return an AlgorithmResult.")
                result.validate_for(problem)

                peak_bytes = None
                if measure_memory:
                    started_tracing_here = False
                    if not tracemalloc.is_tracing():
                        tracemalloc.start()
                        started_tracing_here = True
                    else:
                        tracemalloc.reset_peak()
                    starting_bytes = tracemalloc.get_traced_memory()[0]
                    try:
                        memory_result = solver(
                            problem,
                            max_evaluations,
                            seed=solver_seed,
                            **parameters,
                        )
                        _, peak_bytes_total = tracemalloc.get_traced_memory()
                        peak_bytes = max(0, peak_bytes_total - starting_bytes)
                    finally:
                        if started_tracing_here and tracemalloc.is_tracing():
                            tracemalloc.stop()
                    if not isinstance(memory_result, AlgorithmResult):
                        raise TypeError(
                            f"{algorithm_name} did not return an AlgorithmResult during memory measurement."
                        )
                    memory_result.validate_for(problem)
                    reproducibility_fields = (
                        "solution",
                        "total_weight",
                        "total_value",
                        "evaluations",
                        "infeasible_evaluations",
                        "best_value_history",
                    )
                    if any(
                        getattr(result, field) != getattr(memory_result, field)
                        for field in reproducibility_fields
                    ):
                        raise ValueError(
                            f"{algorithm_name} produced different results for the same seed; "
                            "memory measurement requires reproducible seeded runs."
                        )
                if result.evaluations > max_evaluations:
                    raise ValueError(f"{algorithm_name} exceeded the evaluation budget.")

                if optimum is None:
                    optimality_gap = None
                elif result.total_value > optimum:
                    raise ValueError(
                        f"{algorithm_name} returned value {result.total_value}, "
                        f"which exceeds the supplied optimum {optimum} for {instance_id}."
                    )
                elif optimum == 0:
                    optimality_gap = 0.0
                else:
                    optimality_gap = (optimum - result.total_value) / optimum * 100.0

                rows.append(
                    {
                        "source": "experiment",
                        "instance_id": instance_id,
                        "instance_seed": (instance_seeds or {}).get(instance_id),
                        "capacity_ratio": problem.capacity / sum(problem.weights),
                        "algorithm": algorithm_name,
                        "run": run_index,
                        "seed": solver_seed,
                        "item_count": problem.item_count,
                        "capacity": problem.capacity,
                        "max_evaluations": max_evaluations,
                        "parameters": parameters.copy(),
                        "environment": machine_details.copy(),
                        "solution": result.solution,
                        "total_weight": result.total_weight,
                        "total_value": result.total_value,
                        "evaluations": result.evaluations,
                        "infeasible_evaluations": result.infeasible_evaluations,
                        "infeasible_rate": (
                            result.infeasible_evaluations / result.evaluations
                            if result.evaluations
                            else 0.0
                        ),
                        "elapsed_seconds": result.elapsed_seconds,
                        "peak_memory_bytes": peak_bytes,
                        "optimal_value": optimum,
                        "optimality_gap_percent": optimality_gap,
                        "best_value_history": result.best_value_history,
                    }
                )
    return rows


def summarize_benchmark_rows(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate repeated runs by instance and algorithm.

    The returned rows include median and interquartile range of solution value,
    as well as median runtime, memory, infeasible rate and optimality gap.
    """
    grouped: dict[tuple[str, str], list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        if row.get("source") != "experiment":
            raise ValueError("Only real experiment rows can be summarized.")
        grouped[(str(row["instance_id"]), str(row["algorithm"]))].append(row)

    summaries: list[dict[str, Any]] = []
    for (instance_id, algorithm), group in sorted(grouped.items()):
        values = [float(row["total_value"]) for row in group]
        if len(values) >= 2:
            q1, _, q3 = quantiles(values, n=4, method="inclusive")
        else:
            q1 = q3 = values[0]
        runtimes = [float(row["elapsed_seconds"]) for row in group]
        memory = [
            float(row["peak_memory_bytes"])
            for row in group
            if row.get("peak_memory_bytes") is not None
        ]
        gaps = [
            float(row["optimality_gap_percent"])
            for row in group
            if row.get("optimality_gap_percent") is not None
        ]
        summaries.append(
            {
                "source": "experiment_summary",
                "instance_id": instance_id,
                "algorithm": algorithm,
                "runs": len(group),
                "best_value": max(values),
                "mean_value": mean(values),
                "median_value": median(values),
                "q1_value": q1,
                "q3_value": q3,
                "iqr_value": q3 - q1,
                "median_elapsed_seconds": median(runtimes),
                "median_peak_memory_bytes": median(memory) if memory else None,
                "median_infeasible_rate": median(
                    float(row["infeasible_rate"]) for row in group
                ),
                "median_optimality_gap_percent": median(gaps) if gaps else None,
            }
        )
    return summaries


def export_benchmark_csv(
    rows: Sequence[Mapping[str, Any]],
    output_path: str | Path,
) -> None:
    """Save raw benchmark rows to CSV, encoding compound fields as JSON."""
    if not rows:
        raise ValueError("There are no benchmark rows to export.")
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            encoded = {
                key: json.dumps(value, ensure_ascii=False)
                if isinstance(value, (dict, list, tuple))
                else value
                for key, value in row.items()
            }
            writer.writerow(encoded)


def save_benchmark_plots(
    rows: Sequence[Mapping[str, Any]],
    output_directory: str | Path,
) -> list[Path]:
    """Save comparison charts for real experiment rows using Matplotlib."""
    import matplotlib.pyplot as plt

    summaries = summarize_benchmark_rows(rows)
    if not summaries:
        raise ValueError("There are no experiment summaries to plot.")

    output_path = Path(output_directory)
    output_path.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []

    def grouped_metric(metric: str) -> dict[str, list[tuple[str, float]]]:
        result: dict[str, list[tuple[str, float]]] = defaultdict(list)
        for row in summaries:
            value = row.get(metric)
            if value is not None:
                result[str(row["algorithm"])].append(
                    (str(row["instance_id"]), float(value))
                )
        return result

    charts = (
        ("median_value", "Median solution value", "solution_quality.png"),
        ("median_elapsed_seconds", "Median execution time (seconds)", "execution_time.png"),
        (
            "median_optimality_gap_percent",
            "Median optimality gap (%)",
            "optimality_gap.png",
        ),
        (
            "median_peak_memory_bytes",
            "Median peak Python allocation (bytes)",
            "peak_memory.png",
        ),
        (
            "median_infeasible_rate",
            "Median infeasible evaluation rate",
            "infeasible_rate.png",
        ),
    )
    for metric, ylabel, filename in charts:
        data = grouped_metric(metric)
        if not data:
            continue
        fig, axis = plt.subplots(figsize=(10, 5))
        for algorithm, points in sorted(data.items()):
            points.sort(key=lambda point: point[0])
            axis.plot(
                [point[0] for point in points],
                [point[1] for point in points],
                marker="o",
                label=algorithm,
            )
        axis.set_xlabel("Problem instance")
        axis.set_ylabel(ylabel)
        axis.set_title(ylabel + " by problem instance")
        axis.tick_params(axis="x", labelrotation=45)
        axis.legend()
        fig.tight_layout()
        chart_path = output_path / filename
        fig.savefig(chart_path, dpi=160)
        plt.close(fig)
        created.append(chart_path)
    return created


def main() -> None:
    print("MOCK DATA | Development only. No algorithms were run.")
    for row in mock_benchmark_rows():
        print(row)


if __name__ == "__main__":
    main()
