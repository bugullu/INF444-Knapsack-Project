from collections.abc import Sequence
from dataclasses import dataclass
from math import isfinite

BinaryVector = tuple[int, ...]


def validate_problem_inputs(
    weights: Sequence[int], values: Sequence[int], capacity: int
) -> None:
    """Raise ValueError unless the inputs define a valid problem."""
    if not weights or len(weights) != len(values):
        raise ValueError("Weights and values must have the same nonzero length.")
    if any(type(number) is not int or number <= 0 for number in (*weights, *values, capacity)):
        raise ValueError("Weights, values and capacity must be positive integers.")


def validate_solution(solution: Sequence[int], item_count: int) -> None:
    """Raise ValueError unless the vector has one integer bit per item."""
    if len(solution) != item_count or any(
        type(bit) is not int or bit not in (0, 1) for bit in solution
    ):
        raise ValueError("A solution must have one integer 0 or 1 per item.")


@dataclass(frozen=True)
class KnapsackProblem:
    weights: Sequence[int]
    values: Sequence[int]
    capacity: int

    def __post_init__(self) -> None:
        weights, values = tuple(self.weights), tuple(self.values)
        validate_problem_inputs(weights, values, self.capacity)
        object.__setattr__(self, "weights", weights)
        object.__setattr__(self, "values", values)

    @property
    def item_count(self) -> int:
        return len(self.weights)


@dataclass(frozen=True)
class AlgorithmResult:
    solution: BinaryVector
    total_weight: int
    total_value: int
    evaluations: int
    infeasible_evaluations: int
    elapsed_seconds: float
    best_value_history: tuple[tuple[int, int], ...]

    def __post_init__(self) -> None:
        solution = tuple(self.solution)
        history = tuple((count, value) for count, value in self.best_value_history)
        validate_solution(solution, len(solution))
        for number in (
            self.total_weight, self.total_value, self.evaluations, self.infeasible_evaluations
        ):
            if type(number) is not int or number < 0:
                raise ValueError("Totals and evaluation counts must be nonnegative integers.")
        if self.infeasible_evaluations > self.evaluations:
            raise ValueError("Infeasible evaluations cannot exceed all evaluations.")
        if not isfinite(self.elapsed_seconds) or self.elapsed_seconds < 0:
            raise ValueError("Elapsed seconds must be finite and nonnegative.")
        if self.evaluations or history:
            self._validate_history(history)
        object.__setattr__(self, "solution", solution)
        object.__setattr__(self, "best_value_history", history)

    def _validate_history(self, history: tuple[tuple[int, int], ...]) -> None:
        if not history or history[0] != (0, 0):
            raise ValueError("Heuristic history must start at (0, 0).")
        previous_count, previous_value = -1, -1
        for count, value in history:
            if (
                type(count) is not int or type(value) is not int
                or not previous_count < count <= self.evaluations
                or value <= previous_value
            ):
                raise ValueError("History must record strict improvements at increasing counts.")
            previous_count, previous_value = count, value
        if previous_value != self.total_value:
            raise ValueError("The final history value must match the result value.")
        if len(history) - 1 > self.evaluations - self.infeasible_evaluations:
            raise ValueError("Each improvement requires a feasible evaluation.")

    def validate_for(self, problem: KnapsackProblem) -> None:
        """Check that the returned vector is feasible and its totals are accurate."""
        from core.problem import total_value, total_weight

        weight = total_weight(problem, self.solution)
        value = total_value(problem, self.solution)
        if weight > problem.capacity:
            raise ValueError("The returned solution exceeds capacity.")
        if (weight, value) != (self.total_weight, self.total_value):
            raise ValueError("Result totals must match the returned solution.")
