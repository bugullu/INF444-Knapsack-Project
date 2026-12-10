"""Simulated Annealing with an optional per-evaluation visualization trace."""

from collections.abc import Callable
from dataclasses import dataclass
from math import exp, isfinite
from random import Random
from time import perf_counter
from typing import Literal

from core.models import AlgorithmResult, BinaryVector, KnapsackProblem
from core.problem import total_value, total_weight

MoveOutcome = Literal[
    "accepted_improving",
    "accepted_equal",
    "accepted_worsening",
    "rejected_worsening",
    "infeasible",
]


@dataclass(frozen=True)
class AnnealingStep:
    """One proposal, with current and best values after its decision."""

    evaluation: int
    temperature: float
    candidate_weight: int
    candidate_value: int | None
    current_value: int
    best_value: int
    outcome: MoveOutcome
    move_type: Literal["flip", "swap"] | None = None
    previous_value: int | None = None
    delta: int | None = None
    acceptance_probability: float | None = None
    random_draw: float | None = None


def _positive_float(name: str, value: float) -> float:
    if type(value) in (int, float):
        try:
            converted = float(value)
        except OverflowError:
            pass
        else:
            if isfinite(converted) and converted > 0:
                return converted
    raise ValueError(f"{name} must be a finite positive number.")


def _acceptance_probability(delta: int, temperature: float) -> float:
    if delta >= 0:
        return 1.0

    # Divide as integers first so even very large objective values are supported.
    numerator, denominator = temperature.as_integer_ratio()
    try:
        exponent = (delta * denominator) / numerator
    except OverflowError:
        return 0.0
    return exp(exponent)


def _neighbor(solution: BinaryVector, rng: Random) -> tuple[BinaryVector, Literal["flip", "swap"]]:
    candidate = list(solution)
    if len(solution) > 1 and rng.random() < 0.25:
        selected = [index for index, bit in enumerate(solution) if bit]
        unselected = [index for index, bit in enumerate(solution) if not bit]
        if selected and unselected:
            candidate[rng.choice(selected)] = 0
            candidate[rng.choice(unselected)] = 1
            return tuple(candidate), "swap"

    index = rng.randrange(len(solution))
    candidate[index] = 1 - candidate[index]
    return tuple(candidate), "flip"


def simulated_annealing(
    problem: KnapsackProblem,
    max_evaluations: int,
    seed: int | None = None,
    *,
    initial_temperature: float = 10.0,
    cooling_rate: float = 0.99,
    cooling_schedule: Literal["geometric", "linear"] = "geometric",
    stopping_temperature: float = 0.01,
    on_step: Callable[[AnnealingStep], None] | None = None,
) -> AlgorithmResult:
    """Return the best feasible vector observed within the shared budget.

    Geometric cooling multiplies the temperature by cooling_rate after each
    evaluation. Linear cooling subtracts initial_temperature * (1 - cooling_rate).
    Stop before proposing at or below stopping_temperature. on_step, if supplied,
    receives one event per evaluation and its runtime is included in elapsed time.
    """
    started = perf_counter()
    if type(max_evaluations) is not int or max_evaluations < 0:
        raise ValueError("max_evaluations must be a nonnegative integer.")
    if seed is not None and type(seed) is not int:
        raise ValueError("seed must be an integer or None.")
    initial_temperature = _positive_float("initial_temperature", initial_temperature)
    cooling_rate = _positive_float("cooling_rate", cooling_rate)
    stopping_temperature = _positive_float("stopping_temperature", stopping_temperature)
    if cooling_rate >= 1:
        raise ValueError("cooling_rate must be less than 1.")
    if stopping_temperature > initial_temperature:
        raise ValueError("stopping_temperature must be at most initial_temperature.")
    if cooling_schedule not in ("geometric", "linear"):
        raise ValueError("cooling_schedule must be 'geometric' or 'linear'.")
    if on_step is not None and not callable(on_step):
        raise ValueError("on_step must be callable or None.")

    rng = Random(seed)
    current_solution = best_solution = (0,) * problem.item_count
    current_value = best_value = best_weight = 0
    history = [(0, 0)]
    evaluations = infeasible_evaluations = 0
    temperature = initial_temperature
    linear_fraction = 1 - cooling_rate

    while evaluations < max_evaluations and temperature > stopping_temperature:
        candidate, move_type = _neighbor(current_solution, rng)
        previous_value = current_value
        delta = acceptance_probability = random_draw = None
        candidate_weight = total_weight(problem, candidate)
        evaluations += 1
        candidate_value = None
        outcome: MoveOutcome
        if candidate_weight > problem.capacity:
            infeasible_evaluations += 1
            outcome = "infeasible"
        else:
            candidate_value = total_value(problem, candidate)
            delta = candidate_value - current_value
            if delta >= 0:
                acceptance_probability = 1.0
                outcome = "accepted_improving" if delta > 0 else "accepted_equal"
            else:
                random_draw = rng.random()
                acceptance_probability = _acceptance_probability(delta, temperature)
                outcome = (
                    "accepted_worsening" if random_draw < acceptance_probability
                    else "rejected_worsening"
                )

            if outcome != "rejected_worsening":
                current_solution, current_value = candidate, candidate_value
            if candidate_value > best_value:
                best_solution, best_weight, best_value = candidate, candidate_weight, candidate_value
                history.append((evaluations, best_value))

        if on_step is not None:
            on_step(AnnealingStep(
                evaluation=evaluations,
                temperature=temperature,
                candidate_weight=candidate_weight,
                candidate_value=candidate_value,
                current_value=current_value,
                best_value=best_value,
                outcome=outcome,
                move_type=move_type,
                previous_value=previous_value,
                delta=delta,
                acceptance_probability=acceptance_probability,
                random_draw=random_draw,
            ))
        if cooling_schedule == "geometric":
            temperature = initial_temperature * cooling_rate**evaluations
        else:
            temperature = initial_temperature * (1 - linear_fraction * evaluations)

    result = AlgorithmResult(
        solution=best_solution,
        total_weight=best_weight,
        total_value=best_value,
        evaluations=evaluations,
        infeasible_evaluations=infeasible_evaluations,
        elapsed_seconds=perf_counter() - started,
        best_value_history=tuple(history),
    )
    result.validate_for(problem)
    return result
