import time

from core.models import AlgorithmResult, KnapsackProblem
from core.problem import total_weight, total_value


DP_CELL_LIMIT = 1_000_000


def exact_cells(problem: KnapsackProblem) -> int:
    return (problem.item_count + 1) * (problem.capacity + 1)


def dynamic_programming(problem: KnapsackProblem) -> AlgorithmResult:
    """Find an exact packing by tabulating prefix optima and backtracking."""
    if exact_cells(problem) > DP_CELL_LIMIT:
        raise ValueError(f"Exact reference skipped above {DP_CELL_LIMIT:,} DP table cells.")

    start_time = time.perf_counter()

    n = problem.item_count
    capacity = problem.capacity

    # Each row stores the optimum for the first i items at each capacity.
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        weight = problem.weights[i - 1]
        value = problem.values[i - 1]
        for c in range(capacity + 1):
            dp[i][c] = dp[i - 1][c]
            if weight <= c:
                dp[i][c] = max(dp[i][c], dp[i - 1][c - weight] + value)

    # Keep the earlier packing on ties.
    solution = [0] * n
    c = capacity

    for i in range(n, 0, -1):
        if dp[i][c] != dp[i - 1][c]:
            solution[i - 1] = 1
            c -= problem.weights[i - 1]

    solution = tuple(solution)

    result = AlgorithmResult(
        solution=solution,
        total_weight=total_weight(problem, solution),
        total_value=total_value(problem, solution),
        evaluations=0,
        infeasible_evaluations=0,
        elapsed_seconds=time.perf_counter() - start_time,
        best_value_history=(),
    )

    result.validate_for(problem)
    return result
