from core.models import AlgorithmResult, KnapsackProblem


def hill_climbing(
    problem: KnapsackProblem,
    max_evaluations: int,
    seed: int | None = None,
    **parameters: object,
) -> AlgorithmResult:
    """Search within the evaluation budget using the shared counting rules."""
    raise NotImplementedError("hill climbing is pending implementation.")
