import pytest

from algorithms.genetic_algorithm import genetic_algorithm
from benchmark import generate_problem_instance, run_benchmark_suite
from core.models import KnapsackProblem


def test_problem_generation_is_reproducible():
    first = generate_problem_instance(12, 0.5, seed=2026)
    second = generate_problem_instance(12, 0.5, seed=2026)
    assert first == second


def test_problem_generation_changes_with_seed():
    first = generate_problem_instance(12, 0.5, seed=2026)
    second = generate_problem_instance(12, 0.5, seed=2027)
    assert first != second


@pytest.mark.parametrize(
    "item_count, ratio, seed",
    [(0, 0.5, 1), (2, 0, 1), (2, 1.1, 1), (2, 0.5, True)],
)
def test_invalid_problem_generation_arguments(item_count, ratio, seed):
    with pytest.raises(ValueError):
        generate_problem_instance(item_count, ratio, seed)


def test_benchmark_uses_shared_budget_and_seeds_and_records_metrics():
    problem = KnapsackProblem((2, 3, 4), (3, 5, 6), 5)
    rows = run_benchmark_suite(
        {"tiny": problem},
        {"Genetic Algorithm": genetic_algorithm},
        max_evaluations=70,
        seeds=(11, 22, 33),
        algorithm_parameters={"Genetic Algorithm": {"population_size": 12}},
        optimal_values={"tiny": 8},
    )

    assert len(rows) == 3
    assert {row["seed"] for row in rows} == {11, 22, 33}
    assert all(row["source"] == "experiment" for row in rows)
    assert all(row["max_evaluations"] == 70 for row in rows)
    assert all(row["evaluations"] <= 70 for row in rows)
    assert all(row["optimality_gap_percent"] is not None for row in rows)
    assert all(row["peak_memory_bytes"] >= 0 for row in rows)
    assert all(row["infeasible_rate"] >= 0 for row in rows)


def test_benchmark_without_optimum_marks_gap_as_unavailable():
    problem = KnapsackProblem((2, 3), (3, 5), 3)
    rows = run_benchmark_suite(
        {"case": problem},
        {"GA": genetic_algorithm},
        max_evaluations=10,
        seeds=(5,),
        measure_memory=False,
    )
    assert rows[0]["optimality_gap_percent"] is None
    assert rows[0]["peak_memory_bytes"] is None


def test_benchmark_rejects_invalid_configuration():
    problem = KnapsackProblem((2,), (3,), 2)
    with pytest.raises(ValueError):
        run_benchmark_suite({"case": problem}, {"GA": genetic_algorithm}, max_evaluations=-1, seeds=(1,))
    with pytest.raises(ValueError):
        run_benchmark_suite({"case": problem}, {"GA": genetic_algorithm}, max_evaluations=3, seeds=())


def test_problem_suite_records_reproducible_generation_seeds():
    from benchmark import generate_problem_suite

    first_problems, first_seeds = generate_problem_suite(
        item_counts=(5, 10),
        capacity_ratios=(0.3, 0.6),
        instances_per_setting=2,
        seed=404,
    )
    second_problems, second_seeds = generate_problem_suite(
        item_counts=(5, 10),
        capacity_ratios=(0.3, 0.6),
        instances_per_setting=2,
        seed=404,
    )

    assert len(first_problems) == 8
    assert first_problems == second_problems
    assert first_seeds == second_seeds


def test_summary_and_csv_export(tmp_path):
    from benchmark import export_benchmark_csv, summarize_benchmark_rows

    problem = KnapsackProblem((2, 3, 4), (3, 5, 6), 5)
    rows = run_benchmark_suite(
        {"tiny": problem},
        {"GA": genetic_algorithm},
        max_evaluations=40,
        seeds=(1, 2, 3, 4),
        optimal_values={"tiny": 8},
        measure_memory=False,
    )
    summaries = summarize_benchmark_rows(rows)
    assert len(summaries) == 1
    assert summaries[0]["runs"] == 4
    assert 0 <= summaries[0]["median_optimality_gap_percent"] <= 100
    assert summaries[0]["q3_value"] >= summaries[0]["q1_value"]

    csv_path = tmp_path / "results" / "raw_runs.csv"
    export_benchmark_csv(rows, csv_path)
    assert csv_path.exists()
    assert "instance_id" in csv_path.read_text(encoding="utf-8")


def test_benchmark_rejects_value_above_supplied_dp_optimum():
    from core.models import AlgorithmResult

    def incorrect_solver(problem, max_evaluations, seed=None, **parameters):
        return AlgorithmResult((1, 0), 2, 3, 1, 0, 0.001, ((0, 0), (1, 3)))

    problem = KnapsackProblem((2, 3), (3, 5), 3)
    with pytest.raises(ValueError, match="exceeds the supplied optimum"):
        run_benchmark_suite(
            {"case": problem},
            {"bad": incorrect_solver},
            max_evaluations=2,
            seeds=(1,),
            optimal_values={"case": 2},
            measure_memory=False,
        )
