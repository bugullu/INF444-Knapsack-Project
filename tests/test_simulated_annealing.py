from dataclasses import replace
from itertools import product
from math import exp

import pytest

from algorithms.simulated_annealing import _acceptance_probability, simulated_annealing
from core.models import KnapsackProblem
from data.example import EXAMPLE_PROBLEM, KNOWN_OPTIMAL_SOLUTION, KNOWN_OPTIMAL_VALUE


def brute_force_value(problem):
    return max(
        sum(bit * value for bit, value in zip(bits, problem.values))
        for bits in product((0, 1), repeat=problem.item_count)
        if sum(bit * weight for bit, weight in zip(bits, problem.weights)) <= problem.capacity
    )


def test_shared_example():
    result = simulated_annealing(EXAMPLE_PROBLEM, 100, seed=42)
    assert result.solution == KNOWN_OPTIMAL_SOLUTION
    assert result.total_weight == 5
    assert result.total_value == KNOWN_OPTIMAL_VALUE == brute_force_value(EXAMPLE_PROBLEM)
    assert result.elapsed_seconds >= 0


@pytest.mark.parametrize("budget", [0, 1, 2, 5, 50])
@pytest.mark.parametrize("seed", [0, 1, 123])
def test_feasible_within_budget(budget, seed):
    problem = KnapsackProblem((2, 4, 3, 5, 1), (4, 10, 6, 11, 1), 8)
    result = simulated_annealing(problem, budget, seed)
    assert all(type(bit) is int and bit in (0, 1) for bit in result.solution)
    assert len(result.solution) == problem.item_count
    assert result.total_weight == sum(bit * weight for bit, weight in zip(result.solution, problem.weights))
    assert result.total_value == sum(bit * value for bit, value in zip(result.solution, problem.values))
    assert result.total_weight <= problem.capacity
    assert result.total_value <= brute_force_value(problem)
    assert result.evaluations == budget
    assert 0 <= result.infeasible_evaluations <= budget
    if budget == 0:
        assert result.solution == (0,) * problem.item_count
        assert result.best_value_history == ((0, 0),)


def test_no_item_fits():
    result = simulated_annealing(KnapsackProblem((3, 4), (10, 2), 2), 12, seed=0)
    assert result.solution == (0, 0)
    assert result.total_weight == result.total_value == 0
    assert result.evaluations == result.infeasible_evaluations == 12
    assert result.best_value_history == ((0, 0),)


def test_all_items_fit():
    result = simulated_annealing(KnapsackProblem((1, 2, 3), (4, 5, 6), 6), 100, seed=9)
    assert result.solution == (1, 1, 1)
    assert (result.total_weight, result.total_value) == (6, 15)
    assert result.infeasible_evaluations == 0


def test_single_item_and_repeated_candidate_counting():
    result = simulated_annealing(KnapsackProblem((2,), (5,), 2), 5, seed=0)
    assert result.solution == (1,)
    assert result.best_value_history == ((0, 0), (1, 5))
    assert result.evaluations == 5
    assert result.infeasible_evaluations == 0


def test_same_seed_and_tracing_give_same_search():
    steps, repeated_steps = [], []
    first = simulated_annealing(EXAMPLE_PROBLEM, 40, 11, on_step=steps.append)
    repeat = simulated_annealing(EXAMPLE_PROBLEM, 40, 11, on_step=repeated_steps.append)
    untraced = simulated_annealing(EXAMPLE_PROBLEM, 40, 11)
    assert steps == repeated_steps
    assert replace(first, elapsed_seconds=0) == replace(repeat, elapsed_seconds=0)
    assert replace(first, elapsed_seconds=0) == replace(untraced, elapsed_seconds=0)


@pytest.mark.parametrize(
    "schedule, expected_temperatures",
    [("geometric", [8, 6, 4.5, 3.375, 2.53125]), ("linear", [8, 6, 4])],
)
def test_schedules_stop_at_threshold_and_cool_infeasible_proposals(schedule, expected_temperatures):
    steps = []
    result = simulated_annealing(
        KnapsackProblem((10,), (1,), 1), 100, 1, initial_temperature=8,
        cooling_rate=0.75, cooling_schedule=schedule, stopping_temperature=2,
        on_step=steps.append,
    )
    assert [step.temperature for step in steps] == pytest.approx(expected_temperatures)
    assert result.evaluations == result.infeasible_evaluations == len(expected_temperatures)


def test_starts_at_stopping_temperature():
    steps = []
    result = simulated_annealing(
        EXAMPLE_PROBLEM, 10, initial_temperature=1, stopping_temperature=1, on_step=steps.append,
    )
    assert result.evaluations == 0
    assert result.best_value_history == ((0, 0),)
    assert not steps


@pytest.mark.parametrize(
    "overrides, match",
    [
        ({"max_evaluations": -1}, "max_evaluations"),
        ({"max_evaluations": 1.5}, "max_evaluations"),
        ({"max_evaluations": True}, "max_evaluations"),
        ({"seed": "7"}, "seed"),
        ({"seed": True}, "seed"),
        ({"initial_temperature": True}, "initial_temperature"),
        ({"initial_temperature": float("inf")}, "initial_temperature"),
        ({"initial_temperature": -1}, "initial_temperature"),
        ({"initial_temperature": 10**400}, "initial_temperature"),
        ({"cooling_rate": 0}, "cooling_rate"),
        ({"cooling_rate": 1}, "cooling_rate"),
        ({"cooling_rate": float("nan")}, "cooling_rate"),
        ({"cooling_schedule": "unknown"}, "cooling_schedule"),
        ({"stopping_temperature": 0}, "stopping_temperature"),
        ({"stopping_temperature": 11}, "stopping_temperature"),
        ({"stopping_temperature": "cold"}, "stopping_temperature"),
        ({"on_step": []}, "on_step"),
    ],
)
def test_invalid_parameters(overrides, match):
    arguments = {"max_evaluations": 10, **overrides}
    with pytest.raises(ValueError, match=match):
        simulated_annealing(EXAMPLE_PROBLEM, **arguments)


def test_unknown_parameter():
    with pytest.raises(TypeError, match="cooling_factor"):
        simulated_annealing(EXAMPLE_PROBLEM, 10, cooling_factor=0.9)


def test_metropolis_acceptance_probability():
    assert _acceptance_probability(1, 1.0) == 1.0
    assert _acceptance_probability(0, 1.0) == 1.0
    assert _acceptance_probability(-2, 4.0) == pytest.approx(exp(-0.5))
    assert _acceptance_probability(-2, 1.0) == pytest.approx(exp(-2))
    assert _acceptance_probability(-10**309, 1e308) == pytest.approx(exp(-10))
    assert _acceptance_probability(-10**400, 1.0) == 0.0


@pytest.mark.parametrize(
    "initial_temperature, expected_outcome, expected_current",
    [(1000, "accepted_worsening", 0), (0.1, "rejected_worsening", 50)],
)
def test_worsening_move_decisions(initial_temperature, expected_outcome, expected_current):
    steps = []
    result = simulated_annealing(
        KnapsackProblem((1,), (50,), 1), 2, 0,
        initial_temperature=initial_temperature, on_step=steps.append,
    )
    assert steps[0].outcome == "accepted_improving"
    assert steps[1].outcome == expected_outcome
    assert steps[1].current_value == expected_current
    assert steps[1].best_value == result.total_value == 50
    assert result.solution == (1,)


def test_swap_can_replace_an_item_without_removing_it_first():
    # With capacity 1, reaching value 5 directly from value 2 requires a swap.
    steps = []
    result = simulated_annealing(
        KnapsackProblem((1, 1), (2, 5), 1), 2, 2,
        initial_temperature=0.1, on_step=steps.append,
    )
    previous_values = [0] + [step.current_value for step in steps[:-1]]
    assert any(previous == 2 and step.current_value == 5
               for previous, step in zip(previous_values, steps))
    assert result.total_value == 5


def test_trace_reconstructs_improvement_history():
    steps = []
    result = simulated_annealing(EXAMPLE_PROBLEM, 100, 2, on_step=steps.append)
    assert [step.evaluation for step in steps] == list(range(1, result.evaluations + 1))
    current = best = infeasible_count = 0
    history = [(0, 0)]
    for step in steps:
        if step.outcome == "infeasible":
            assert step.candidate_weight > EXAMPLE_PROBLEM.capacity
            assert step.candidate_value is None
            infeasible_count += 1
        else:
            assert step.candidate_weight <= EXAMPLE_PROBLEM.capacity
            assert step.candidate_value is not None
            if step.outcome == "accepted_improving":
                assert step.candidate_value > current
            elif step.outcome == "accepted_equal":
                assert step.candidate_value == current
            else:
                assert step.candidate_value < current
            if step.outcome != "rejected_worsening":
                current = step.candidate_value
            if step.candidate_value > best:
                best = step.candidate_value
                history.append((step.evaluation, best))
        assert (step.current_value, step.best_value) == (current, best)
    assert infeasible_count == result.infeasible_evaluations
    assert tuple(history) == result.best_value_history
