
import random
import time

from core.models import AlgorithmResult, KnapsackProblem
from core.problem import total_weight, total_value, is_feasible


def hill_climbing(
    problem: KnapsackProblem,
    max_evaluations: int,
    seed: int | None = None,
    **parameters: object,
) -> AlgorithmResult:
    """Search within the evaluation budget using the shared counting rules."""
    if type(max_evaluations) is not int or max_evaluations < 0:
        raise ValueError("max_evaluations must be a nonnegative integer.")

    start_time = time.perf_counter()
    rng = random.Random(seed)

    best_solution = tuple([0] * problem.item_count)
    best_value = 0
    evaluations = 0
    infeasible_evaluations = 0
    history = [(0, 0)]

    if max_evaluations == 0:
        return AlgorithmResult(
            solution=best_solution,
            total_weight=0,
            total_value=0,
            evaluations=0,
            infeasible_evaluations=0,
            elapsed_seconds=time.perf_counter() - start_time,
            best_value_history=((0, 0),),
        )

    while evaluations < max_evaluations:
        neighbor = list(best_solution)

        index = rng.randrange(problem.item_count)
        neighbor[index] = 1 - neighbor[index]
        neighbor = tuple(neighbor)

        evaluations += 1

        if not is_feasible(problem, neighbor):
            infeasible_evaluations += 1
            continue

        neighbor_value = total_value(problem, neighbor)

        if neighbor_value > best_value:
            best_solution = neighbor
            best_value = neighbor_value
            history.append((evaluations, best_value))

    result = AlgorithmResult(
        solution=best_solution,
        total_weight=total_weight(problem, best_solution),
        total_value=best_value,
        evaluations=evaluations,
        infeasible_evaluations=infeasible_evaluations,
        elapsed_seconds=time.perf_counter() - start_time,
        best_value_history=tuple(history),
    )

    result.validate_for(problem)
    return result
