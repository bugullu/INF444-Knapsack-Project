from core.models import AlgorithmResult, KnapsackProblem


def genetic_algorithm(
    problem: KnapsackProblem,
    max_evaluations: int,
    seed: int | None = None,
    **parameters: object,
) -> AlgorithmResult:
    """Search within the evaluation budget using the shared counting rules."""
    raise NotImplementedError("genetic algorithm is pending implementation.")
