
import time

from core.models import AlgorithmResult, KnapsackProblem
from core.problem import total_weight, total_value


def dynamic_programming(problem: KnapsackProblem) -> AlgorithmResult:
    """Résoudre exactement le problème du sac à dos 0-1 avec la programmation dynamique."""

    start_time = time.perf_counter()

    n = problem.item_count
    capacity = problem.capacity

    # dp[i][c] = valeur maximale obtenue avec les i premiers objets
    # et une capacité c
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]

    # Remplissage du tableau DP
    for i in range(1, n + 1):
        poids = problem.weights[i - 1]
        valeur = problem.values[i - 1]

        for c in range(capacity + 1):
            # Ne pas sélectionner l'objet actuel
            dp[i][c] = dp[i - 1][c]

            # Sélectionner l'objet si sa capacité le permet
            if poids <= c:
                dp[i][c] = max(
                    dp[i][c],
                    dp[i - 1][c - poids] + valeur
                )

    # Reconstruction de la solution optimale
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
