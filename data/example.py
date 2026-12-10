"""Hand-checkable example and synthetic results for development only."""

from core.models import AlgorithmResult, KnapsackProblem

EXAMPLE_PROBLEM = KnapsackProblem(weights=(2, 3, 4), values=(3, 5, 6), capacity=5)
KNOWN_OPTIMAL_SOLUTION = (1, 1, 0)
KNOWN_OPTIMAL_VALUE = 8

# Synthetic counts, history and timing. No solver ran.
MOCK_RESULTS = {
    "Hill Climbing": AlgorithmResult((0, 1, 0), 3, 5, 4, 1, 0.002, ((0, 0), (2, 5))),
    "Simulated Annealing": AlgorithmResult((1, 1, 0), 5, 8, 4, 2, 0.003, ((0, 0), (4, 8))),
    "Genetic Algorithm": AlgorithmResult((0, 0, 1), 4, 6, 4, 1, 0.004, ((0, 0), (3, 6))),
}
