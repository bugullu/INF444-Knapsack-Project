from collections.abc import Sequence

from core.models import KnapsackProblem, validate_solution


def total_weight(problem: KnapsackProblem, solution: Sequence[int]) -> int:
    validate_solution(solution, problem.item_count)
    return sum(weight for weight, selected in zip(problem.weights, solution) if selected)


def total_value(problem: KnapsackProblem, solution: Sequence[int]) -> int:
    validate_solution(solution, problem.item_count)
    return sum(value for value, selected in zip(problem.values, solution) if selected)


def is_feasible(problem: KnapsackProblem, solution: Sequence[int]) -> bool:
    return total_weight(problem, solution) <= problem.capacity
