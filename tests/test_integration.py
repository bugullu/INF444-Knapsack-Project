"""Integration checks using only real solver outputs."""

import csv
from dataclasses import replace
from itertools import product
from statistics import median

import pytest

from algorithms.dynamic_programming import dynamic_programming
from algorithms.genetic_algorithm import genetic_algorithm
from algorithms.hill_climbing import hill_climbing
from algorithms.simulated_annealing import simulated_annealing
from benchmark import (
    export_benchmark_csv, generate_problem_instance, generate_problem_suite,
    run_benchmark_suite, save_benchmark_plots, summarize_benchmark_rows,
)
from core.models import KnapsackProblem
from data.example import EXAMPLE_PROBLEM

HEURISTICS = {"HC": hill_climbing, "SA": simulated_annealing, "GA": genetic_algorithm}


@pytest.mark.parametrize("problem", [
    EXAMPLE_PROBLEM,
    KnapsackProblem((4,), (6,), 4),
    KnapsackProblem((4,), (6,), 3),
    KnapsackProblem((2, 3), (5, 5), 1),
    KnapsackProblem((2, 3), (5, 5), 3),
    *(generate_problem_instance(n, ratio, seed=n) for n in (3, 6, 9, 12)
      for ratio in (0.2, 0.5, 1.0)),
])
def test_against_exhaustive_search(problem):
    feasible = {
        bits: sum(v * b for v, b in zip(problem.values, bits))
        for bits in product((0, 1), repeat=problem.item_count)
        if sum(w * b for w, b in zip(problem.weights, bits)) <= problem.capacity
    }
    optimum = max(feasible.values())
    exact = dynamic_programming(problem)
    exact.validate_for(problem)
    assert feasible[exact.solution] == exact.total_value == optimum
    assert exact.evaluations == exact.infeasible_evaluations == 0
    assert exact.best_value_history == ()
    for solve in HEURISTICS.values():
        for budget in (0, 1, 57):
            result = solve(problem, budget, seed=13)
            repeat = solve(problem, budget, seed=13)
            assert replace(result, elapsed_seconds=0) == replace(repeat, elapsed_seconds=0)
            result.validate_for(problem)
            assert feasible[result.solution] == result.total_value <= optimum
            assert result.evaluations == budget  # Below the default cooling threshold count.
            assert result.best_value_history[0] == (0, 0)
            assert result.best_value_history[-1][1] == result.total_value
            if not budget:
                assert result.solution == (0,) * problem.item_count
            if problem.capacity >= sum(problem.weights):
                assert result.infeasible_evaluations == 0


def test_hill_counts_rejections_and_repeated_proposals():
    rejected = hill_climbing(KnapsackProblem((2,), (4,), 1), 9, 0)
    assert rejected.evaluations == rejected.infeasible_evaluations == 9
    assert rejected.best_value_history == ((0, 0),)
    accepted = hill_climbing(KnapsackProblem((2,), (4,), 2), 9, 0)
    assert accepted.evaluations == 9 and accepted.infeasible_evaluations == 0
    assert accepted.best_value_history == ((0, 0), (1, 4))


@pytest.mark.parametrize("budget, options", [
    (-1, {}), (True, {}), (1.5, {}), (0, {"seed": True}),
    (2, {"seed": "5"}), (1, {"restarts": 2}),
])
def test_hill_invalid_parameters(budget, options):
    with pytest.raises(ValueError):
        hill_climbing(EXAMPLE_PROBLEM, budget, **options)


def test_large_integers_and_dp_guard():
    large = KnapsackProblem((10**400,), (1,), 10**400)
    genetic_algorithm(large, 10, 3).validate_for(large)
    with pytest.raises(ValueError, match="mutation_rate"):
        genetic_algorithm(large, 10, 3, mutation_rate=10**400)
    with pytest.raises(ValueError, match="cells"):
        dynamic_programming(large)


def test_no_visualization_during_benchmark():
    with pytest.raises(ValueError, match="on_step"):
        run_benchmark_suite({"example": EXAMPLE_PROBLEM}, HEURISTICS,
                            max_evaluations=5, seeds=[1],
                            algorithm_parameters={"SA": {"on_step": print}})


def test_benchmark_smoke(tmp_path):
    problems, seeds = generate_problem_suite([6, 12], [0.3, 0.7], 1, 404)
    optima = {name: dynamic_programming(p).total_value for name, p in problems.items()}
    rows = run_benchmark_suite(problems, HEURISTICS, max_evaluations=1000,
                               seeds=[11, 22], instance_seeds=seeds, optimal_values=optima)
    summaries = summarize_benchmark_rows(rows)
    assert len(rows) == 24 and len(summaries) == 12
    for row in rows:
        assert row["source"] == "experiment" and row["max_evaluations"] == 1000
        assert row["evaluations"] == (688 if row["algorithm"] == "SA" else 1000)
        assert row["optimal_value"] == optima[row["instance_id"]]
        assert 0 <= row["optimality_gap_percent"] <= 100
    for summary in summaries:
        group = [r for r in rows if r["instance_id"] == summary["instance_id"]
                 and r["algorithm"] == summary["algorithm"]]
        assert {r["seed"] for r in group} == {11, 22}
        assert summary["median_value"] == median(r["total_value"] for r in group)
    for name, data in [("runs", rows), ("summary", summaries)]:
        path = tmp_path / f"{name}.csv"
        export_benchmark_csv(data, path)
        with path.open(encoding="utf-8", newline="") as stream:
            assert len(list(csv.DictReader(stream))) == len(data)
    charts = save_benchmark_plots(rows, tmp_path)
    assert len(charts) == 5
    assert all(path.read_bytes().startswith(b"\x89PNG") for path in charts)
    print("DP optima", optima)


def test_genetic_counts_duplicate_overweight_submissions():
    # With seed 4 both initial random draws are below 0.25. Both parents
    # select the overweight item, so mutation-free children do too.
    problem = KnapsackProblem((2,), (5,), 1)
    run = genetic_algorithm(problem, 11, 4, population_size=2, mutation_rate=0)
    assert run.evaluations == run.infeasible_evaluations == 11
    assert run.best_value_history == ((0, 0),)
