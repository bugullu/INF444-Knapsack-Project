"""Genetic Algorithm for the 0-1 Knapsack Problem.

The implementation follows the shared evaluation-budget and result contracts
in README.md. Every initial chromosome and every newly generated offspring is
submitted exactly once, including duplicate chromosomes and infeasible ones.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from math import isfinite
from time import perf_counter
from typing import Any

from core.models import AlgorithmResult, KnapsackProblem


@dataclass(frozen=True)
class _Individual:
    """A chromosome whose weight and value have already been evaluated."""

    genes: tuple[int, ...]
    weight: int
    value: int
    feasible: bool

def _integer_parameter(name: str, value: Any, minimum: int) -> int:
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer greater than or equal to {minimum}.")
    return value


def _rate_parameter(name: str, value: Any) -> float:
    if type(value) not in (int, float) or not 0 <= value <= 1 or not isfinite(value):
        raise ValueError(f"{name} must be a finite number between 0 and 1.")
    return float(value)


def genetic_algorithm(
    problem: KnapsackProblem,
    max_evaluations: int,
    seed: int | None = None,
    **parameters: object,
) -> AlgorithmResult:
    """Search for a high-value feasible subset using a genetic algorithm.

    Parameters
    ----------
    problem:
        A validated 0-1 knapsack instance.
    max_evaluations:
        Maximum number of submitted chromosomes. Duplicate and infeasible
        chromosomes count toward this budget.
    seed:
        Optional random seed for reproducible runs.
    population_size:
        Number of chromosomes in a full population (default: 40).
    crossover_rate:
        Probability of applying one-point crossover (default: 0.8).
    mutation_rate:
        Per-gene mutation probability (default: 1 / item_count).
    tournament_size:
        Number of candidates sampled for tournament selection (default: 3).
    elitism:
        Number of best individuals copied to the next generation without
        resubmission (default: 1).

    Returns
    -------
    AlgorithmResult
        The best feasible chromosome found, with exact evaluation accounting.
    """
    started = perf_counter()

    if type(max_evaluations) is not int or max_evaluations < 0:
        raise ValueError("max_evaluations must be a nonnegative integer.")
    if seed is not None and type(seed) is not int:
        raise ValueError("seed must be an integer or None.")

    allowed = {
        "population_size",
        "crossover_rate",
        "mutation_rate",
        "tournament_size",
        "elitism",
    }
    unknown = set(parameters) - allowed
    if unknown:
        names = ", ".join(sorted(unknown))
        raise ValueError(f"Unknown Genetic Algorithm parameter(s): {names}.")

    population_size = _integer_parameter(
        "population_size", parameters.get("population_size", 40), 2
    )
    crossover_rate = _rate_parameter(
        "crossover_rate", parameters.get("crossover_rate", 0.8)
    )
    mutation_rate = _rate_parameter(
        "mutation_rate", parameters.get("mutation_rate", 1 / problem.item_count)
    )
    tournament_size = _integer_parameter(
        "tournament_size", parameters.get("tournament_size", 3), 1
    )
    elitism = _integer_parameter("elitism", parameters.get("elitism", 1), 0)
    if elitism >= population_size:
        raise ValueError("elitism must be smaller than population_size.")

    rng = random.Random(seed)
    item_count = problem.item_count
    total_item_weight = sum(problem.weights)

    evaluations = 0
    infeasible_evaluations = 0
    best_solution = (0,) * item_count
    best_weight = 0
    best_value = 0
    history: list[tuple[int, int]] = [(0, 0)]

    def submit(genes: tuple[int, ...]) -> _Individual | None:
        """Evaluate one new submission and update the global feasible best."""
        nonlocal evaluations, infeasible_evaluations
        nonlocal best_solution, best_weight, best_value

        if evaluations >= max_evaluations:
            return None

        evaluations += 1
        weight = sum(w for w, bit in zip(problem.weights, genes) if bit)
        value = sum(v for v, bit in zip(problem.values, genes) if bit)
        feasible = weight <= problem.capacity

        if not feasible:
            infeasible_evaluations += 1
        elif value > best_value:
            best_solution = genes
            best_weight = weight
            best_value = value
            history.append((evaluations, value))

        return _Individual(genes, weight, value, feasible)

    def rank_key(individual: _Individual) -> tuple[int, int, int]:
        # Feasible solutions are preferred, then higher value, then lower
        # weight. Stable sorting preserves first-seen individuals on ties.
        if individual.feasible:
            return (1, individual.value, -individual.weight)
        return (0, -(individual.weight - problem.capacity), individual.value)

    def tournament_select(population: list[_Individual]) -> _Individual:
        sample_size = min(tournament_size, len(population))
        contestants = rng.sample(population, sample_size)
        return max(contestants, key=rank_key)

    def crossover(
        parent_a: tuple[int, ...], parent_b: tuple[int, ...]
    ) -> tuple[tuple[int, ...], tuple[int, ...]]:
        if item_count < 2 or rng.random() >= crossover_rate:
            return parent_a, parent_b
        point = rng.randrange(1, item_count)
        child_a = parent_a[:point] + parent_b[point:]
        child_b = parent_b[:point] + parent_a[point:]
        return child_a, child_b

    def mutate(genes: tuple[int, ...]) -> tuple[int, ...]:
        return tuple(
            1 - bit if rng.random() < mutation_rate else bit for bit in genes
        )

    if max_evaluations > 0:
        # Bias initial chromosomes toward sparse subsets. This makes feasible
        # candidates more likely under tight capacities without repairing or
        # silently discarding any generated chromosome.
        inclusion_probability = 0.5 * (min(problem.capacity, total_item_weight) / total_item_weight)
        initial_population_size = min(
            population_size,
            max(2, min(population_size // 2 or 1, max_evaluations // 4)),
        )
        if max_evaluations == 1:
            initial_population_size = 1

        population: list[_Individual] = []
        for _ in range(initial_population_size):
            if evaluations >= max_evaluations:
                break
            genes = tuple(
                1 if rng.random() < inclusion_probability else 0
                for _ in range(item_count)
            )
            individual = submit(genes)
            if individual is not None:
                population.append(individual)

        # A budget smaller than the initial population is still respected.
        # With at least one evaluated chromosome, the algorithm can continue
        # generating offspring until the budget is exhausted.
        while population and evaluations < max_evaluations:
            ranked = sorted(population, key=rank_key, reverse=True)
            next_population = ranked[:elitism]

            while len(next_population) < population_size and evaluations < max_evaluations:
                parent_a = tournament_select(population)
                parent_b = tournament_select(population)
                child_a, child_b = crossover(parent_a.genes, parent_b.genes)

                for child in (child_a, child_b):
                    if len(next_population) >= population_size or evaluations >= max_evaluations:
                        break
                    mutated = mutate(child)
                    individual = submit(mutated)
                    if individual is not None:
                        next_population.append(individual)

            if not next_population:
                break
            population = next_population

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
