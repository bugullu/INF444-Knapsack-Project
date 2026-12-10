from core.models import AlgorithmResult, KnapsackProblem


def simulated_annealing(
    problem: KnapsackProblem,
    max_evaluations: int,
    seed: int | None = None,
    **parameters: object,
) -> AlgorithmResult:
    """Search within the evaluation budget using the shared counting rules."""
    raise NotImplementedError("simulated annealing is pending implementation.")
