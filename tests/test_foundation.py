import pytest

from benchmark import mock_benchmark_rows
from core.models import AlgorithmResult, KnapsackProblem, validate_solution
from core.problem import is_feasible, total_value, total_weight
from data.example import EXAMPLE_PROBLEM, KNOWN_OPTIMAL_SOLUTION, KNOWN_OPTIMAL_VALUE


@pytest.mark.parametrize(
    "weights, values, capacity",
    [
        ([], [], 1), ([1], [2, 3], 1), ([0], [1], 1), ([-1], [1], 1),
        ([1], [0], 1), ([1], [1], 0), ([True], [1], 1),
        ([1], [1.0], 1), ([1], [1], True), ([1], [1], 1.0),
    ],
)
def test_invalid_problem(weights, values, capacity):
    with pytest.raises(ValueError):
        KnapsackProblem(weights, values, capacity)


def test_problem_copies_inputs():
    weights = [2]
    problem = KnapsackProblem(weights, [3], 2)
    weights[0] = 100
    assert problem.weights == (2,)
    assert problem.item_count == 1


@pytest.mark.parametrize("solution", [(1, 0), (1, 0, 0, 0), (1, 2, 0), (0, 1.0, 0), (True, 0, 1)])
def test_invalid_vector(solution):
    with pytest.raises(ValueError):
        validate_solution(solution, EXAMPLE_PROBLEM.item_count)
    with pytest.raises(ValueError):
        is_feasible(EXAMPLE_PROBLEM, solution)


def test_scoring_and_feasibility():
    validate_solution(KNOWN_OPTIMAL_SOLUTION, EXAMPLE_PROBLEM.item_count)
    assert total_weight(EXAMPLE_PROBLEM, KNOWN_OPTIMAL_SOLUTION) == 5
    assert total_value(EXAMPLE_PROBLEM, KNOWN_OPTIMAL_SOLUTION) == KNOWN_OPTIMAL_VALUE
    assert is_feasible(EXAMPLE_PROBLEM, KNOWN_OPTIMAL_SOLUTION)
    assert is_feasible(EXAMPLE_PROBLEM, [0, 0, 0])
    assert total_value(EXAMPLE_PROBLEM, (1, 0, 1)) == 9
    assert not is_feasible(EXAMPLE_PROBLEM, (1, 0, 1))


def test_valid_results():
    AlgorithmResult([1, 1, 0], 5, 8, 3, 1, 0.1, [(0, 0), (3, 8)]).validate_for(EXAMPLE_PROBLEM)
    AlgorithmResult((1, 1, 0), 5, 8, 0, 0, 0.1, ()).validate_for(EXAMPLE_PROBLEM)
    AlgorithmResult((0, 0, 0), 0, 0, 0, 0, 0.1, ((0, 0),)).validate_for(EXAMPLE_PROBLEM)


@pytest.mark.parametrize(
    "evaluations, infeasible, elapsed, history",
    [
        (2, 3, 0.1, ((0, 0), (2, 8))),
        (2, 0, float("nan"), ((0, 0), (2, 8))),
        (2, 0, 0.1, ((0, 0), (3, 8))),
        (2, 0, 0.1, ((0, 0), (2, 7))),
        (2, 0, 0.1, ((0, 0), (1, 8), (2, 8))),
        (2, 2, 0.1, ((0, 0), (2, 8))),
        (2, 0, 0.1, ()),
    ],
)
def test_invalid_result_metrics(evaluations, infeasible, elapsed, history):
    with pytest.raises(ValueError):
        AlgorithmResult((1, 1, 0), 5, 8, evaluations, infeasible, elapsed, history)


@pytest.mark.parametrize("solution, weight, value", [((1, 0, 1), 6, 9), ((1, 1, 0), 4, 8)])
def test_result_validates_against_problem(solution, weight, value):
    with pytest.raises(ValueError):
        AlgorithmResult(solution, weight, value, 0, 0, 0.1, ()).validate_for(EXAMPLE_PROBLEM)


def test_benchmark_rows_are_labeled():
    rows = mock_benchmark_rows()
    assert len(rows) == 3
    assert all(row["source"] == "mock" for row in rows)
