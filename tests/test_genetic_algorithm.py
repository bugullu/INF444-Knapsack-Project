import pytest

from algorithms.genetic_algorithm import genetic_algorithm
from core.models import KnapsackProblem
from core.problem import total_weight
from data.example import EXAMPLE_PROBLEM, KNOWN_OPTIMAL_VALUE


def test_zero_budget_returns_known_feasible_baseline():
    result = genetic_algorithm(EXAMPLE_PROBLEM, 0, seed=7)

    assert result.solution == (0, 0, 0)
    assert result.total_weight == 0
    assert result.total_value == 0
    assert result.evaluations == 0
    assert result.infeasible_evaluations == 0
    assert result.best_value_history == ((0, 0),)
    result.validate_for(EXAMPLE_PROBLEM)


def test_result_is_valid_and_respects_budget():
    for budget in (1, 2, 5, 17, 100):
        result = genetic_algorithm(EXAMPLE_PROBLEM, budget, seed=12)
        result.validate_for(EXAMPLE_PROBLEM)
        assert result.evaluations <= budget
        assert result.infeasible_evaluations <= result.evaluations
        assert total_weight(EXAMPLE_PROBLEM, result.solution) <= EXAMPLE_PROBLEM.capacity
        assert result.best_value_history[0] == (0, 0)
        assert result.best_value_history[-1][1] == result.total_value


def test_small_example_can_reach_known_optimum():
    result = genetic_algorithm(
        EXAMPLE_PROBLEM,
        300,
        seed=42,
        population_size=20,
        mutation_rate=0.2,
    )
    assert result.total_value == KNOWN_OPTIMAL_VALUE
    assert result.solution == (1, 1, 0)


def test_fixed_seed_is_reproducible_except_for_runtime():
    first = genetic_algorithm(EXAMPLE_PROBLEM, 120, seed=123)
    second = genetic_algorithm(EXAMPLE_PROBLEM, 120, seed=123)

    assert first.solution == second.solution
    assert first.total_weight == second.total_weight
    assert first.total_value == second.total_value
    assert first.evaluations == second.evaluations
    assert first.infeasible_evaluations == second.infeasible_evaluations
    assert first.best_value_history == second.best_value_history


def test_one_item_problem_is_supported():
    problem = KnapsackProblem(weights=(4,), values=(9,), capacity=4)
    result = genetic_algorithm(problem, 50, seed=3, population_size=6)
    result.validate_for(problem)
    assert result.solution in ((0,), (1,))
    assert result.total_weight <= problem.capacity


@pytest.mark.parametrize("budget", [-1, 1.5, True])
def test_invalid_budget_is_rejected(budget):
    with pytest.raises(ValueError):
        genetic_algorithm(EXAMPLE_PROBLEM, budget)


@pytest.mark.parametrize("seed", [True, 1.5, "4"])
def test_invalid_seed_is_rejected(seed):
    with pytest.raises(ValueError):
        genetic_algorithm(EXAMPLE_PROBLEM, 10, seed=seed)


@pytest.mark.parametrize(
    "parameters",
    [
        {"population_size": 1},
        {"population_size": 5.0},
        {"crossover_rate": -0.1},
        {"crossover_rate": 1.1},
        {"mutation_rate": float("nan")},
        {"tournament_size": 0},
        {"elitism": -1},
        {"elitism": 40},
        {"not_a_parameter": 1},
    ],
)
def test_invalid_parameters_are_rejected(parameters):
    with pytest.raises(ValueError):
        genetic_algorithm(EXAMPLE_PROBLEM, 100, **parameters)


def test_empty_or_tight_problem_still_returns_feasible_solution():
    problem = KnapsackProblem(weights=(9, 10, 11), values=(15, 17, 19), capacity=1)
    result = genetic_algorithm(problem, 100, seed=9)
    result.validate_for(problem)
    assert result.total_weight == 0
    assert result.total_value == 0
