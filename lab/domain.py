"""Problem building, scenario definitions and solver integration for Streamlit."""

import csv
import io
from collections.abc import Callable
from dataclasses import dataclass
from math import exp, isfinite
from random import Random

from algorithms.dynamic_programming import dynamic_programming
from algorithms.genetic_algorithm import genetic_algorithm
from algorithms.hill_climbing import hill_climbing
from algorithms.simulated_annealing import AnnealingStep, simulated_annealing
from core.models import AlgorithmResult, KnapsackProblem
from core.problem import total_value, total_weight
from data.example import EXAMPLE_PROBLEM, KNOWN_OPTIMAL_VALUE

MAX_ITEMS = 250
MAX_NUMBER = 1_000_000
MAX_BUDGET = 10_000
MAX_TRACE = 3_000
DP_CELL_LIMIT = 1_000_000


@dataclass(frozen=True)
class Solver:
    label: str
    color: str
    description: str
    solve: Callable[..., AlgorithmResult]
    exact: bool = False


SOLVERS = {
    "hill": Solver("Hill Climbing", "#72aaff", "Local search that improves a candidate solution.", hill_climbing),
    "annealing": Solver("Simulated Annealing", "#47e4ce", "Temperature-controlled search that can accept losses.", simulated_annealing),
    "genetic": Solver("Genetic Algorithm", "#c19aff", "Population search using selection and variation.", genetic_algorithm),
    "dp": Solver("Dynamic Programming", "#e3edf9", "Exact reference based on item and capacity states.", dynamic_programming, True),
}


@dataclass(frozen=True)
class Run:
    result: AlgorithmResult
    budget: int | None
    seed: int | None
    settings: dict
    steps: tuple[AnnealingStep, ...] = ()


def probe_solvers() -> dict[str, str]:
    """Detect unfinished placeholders using a tiny, fixed interface check."""
    tiny = KnapsackProblem((1,), (1,), 1)
    statuses = {}
    for key, solver in SOLVERS.items():
        try:
            if solver.exact:
                solver.solve(tiny).validate_for(tiny)
            else:
                solver.solve(tiny, 0, 0).validate_for(tiny)
        except NotImplementedError:
            statuses[key] = "Pending"
        except Exception:
            statuses[key] = "Interface check failed"
        else:
            statuses[key] = "Available"
    return statuses


def positive_integer(value, label: str) -> int:
    try:
        number = int(value)
        valid = not isinstance(value, bool) and number == value and 1 <= number <= MAX_NUMBER
    except (TypeError, ValueError, OverflowError):
        valid = False
    if not valid:
        raise ValueError(f"{label} must be a whole number from 1 to {MAX_NUMBER:,}.")
    return number


def create_problem(rows, capacity) -> KnapsackProblem:
    if not 1 <= len(rows) <= MAX_ITEMS:
        raise ValueError(f"Provide between 1 and {MAX_ITEMS} items.")
    weights, values = [], []
    for index, row in enumerate(rows, start=1):
        weights.append(positive_integer(row["Weight"], f"Item {index} weight"))
        values.append(positive_integer(row["Value"], f"Item {index} value"))
    return KnapsackProblem(weights, values, positive_integer(capacity, "Capacity"))


def generate_problem(size: int, seed: int, capacity_share: float = 0.42, correlated: bool = False):
    if not 1 <= size <= MAX_ITEMS or not 0 < capacity_share <= 1:
        raise ValueError("Choose a valid item count and capacity share.")
    rng = Random(seed)
    weights = tuple(rng.randint(2, 35) for _ in range(size))
    values = tuple(
        max(1, 3 * weight + rng.randint(-6, 6)) if correlated else rng.randint(4, 95)
        for weight in weights
    )
    return KnapsackProblem(weights, values, max(1, round(sum(weights) * capacity_share)))


def scenarios():
    paired = generate_problem(12, 14)
    return {
        "Classroom example": (EXAMPLE_PROBLEM, "Three items and capacity 5. Items 1 and 2 give the hand-checked optimum of 8."),
        "Tight capacity": (KnapsackProblem(paired.weights, paired.values, 24), "Scarce capacity makes many additions infeasible. Compare with Relaxed capacity, which uses the same items."),
        "Relaxed capacity": (KnapsackProblem(paired.weights, paired.values, sum(paired.weights)), "Every item fits together. Since all values are positive, selecting all items is optimal."),
        "Hand-checkable optimum": (KnapsackProblem((2, 3, 4, 5), (3, 4, 5, 8), 7), "Items 1 and 4 give value 11. Three items weigh at least 9, so checking singles and pairs verifies the optimum."),
        "Larger random instance": (generate_problem(90, 2026), "Ninety reproducible items from seed 2026. The item set is large enough to make manual search impractical."),
        "Correlated weights and values": (generate_problem(28, 81, correlated=True), "Heavier items tend to be worth more. Similar value-to-weight ratios make the discrete combinations important."),
        "Single-move local optimum": (KnapsackProblem((3, 3, 6), (6, 6, 15), 6), "Selecting items 1 and 2 gives 12. Every feasible flip or one-for-one swap lowers value, but item 3 alone gives 15."),
    }


def manual_solution(problem: KnapsackProblem, selected: list[int]):
    indices = set(selected)
    if any(type(index) is not int or not 0 <= index < problem.item_count for index in indices):
        raise ValueError("Select only items from the active problem.")
    bits = tuple(int(index in indices) for index in range(problem.item_count))
    return bits, total_weight(problem, bits), total_value(problem, bits)


def probability(temperature: float, loss: float) -> float:
    if not isfinite(temperature) or temperature <= 0 or not isfinite(loss) or loss < 0:
        raise ValueError("Temperature must be positive and loss must be nonnegative.")
    return exp(-loss / temperature)


def validate_settings(settings: dict) -> None:
    initial = settings["initial_temperature"]
    stopping = settings["stopping_temperature"]
    rate = settings["cooling_rate"]
    if not all(isfinite(value) for value in (initial, stopping, rate)):
        raise ValueError("Temperature and rate must be finite.")
    if not 0 < stopping <= initial:
        raise ValueError("Stopping temperature must be positive and at most the initial temperature.")
    if not 0 < rate < 1:
        raise ValueError("Cooling rate must be strictly between 0 and 1.")
    if settings["cooling_schedule"] not in ("geometric", "linear"):
        raise ValueError("Choose a supported cooling schedule.")


def exact_cells(problem: KnapsackProblem) -> int:
    return (problem.item_count + 1) * (problem.capacity + 1)


def execute(key, problem, budget, seed, settings=None, trace=False) -> Run:
    solver = SOLVERS[key]
    steps = []
    options = dict(settings or {}) if key == "annealing" else {}
    if solver.exact:
        if exact_cells(problem) > DP_CELL_LIMIT:
            raise ValueError(f"Exact reference skipped above {DP_CELL_LIMIT:,} DP table cells.")
        result = solver.solve(problem)
    else:
        limit = MAX_TRACE if trace else MAX_BUDGET
        if type(budget) is not int or not 0 <= budget <= limit:
            raise ValueError(f"Evaluation budget must be between 0 and {limit:,}.")
        if options:
            validate_settings(options)
        if trace and key == "annealing":
            result = solver.solve(problem, budget, seed, **options, on_step=steps.append)
        else:
            result = solver.solve(problem, budget, seed, **options)
        if result.evaluations > budget:
            raise ValueError("Solver exceeded its evaluation budget.")
    result.validate_for(problem)
    return Run(result, None if solver.exact else budget, None if solver.exact else seed, options, tuple(steps))


def run_comparison(problem, budget, seed, settings, keys):
    runs, issues = {}, {}
    for key in keys:
        try:
            runs[key] = execute(key, problem, budget, seed, settings)
        except NotImplementedError:
            issues[key] = "Implementation pending."
        except Exception as exc:
            issues[key] = f"{type(exc).__name__}: {exc}"
    return runs, issues


def optimality_gap(value: int, optimum: int | None) -> float | None:
    if optimum is None or value > optimum:
        return None
    return (optimum - value) / optimum if optimum else 0.0


def convergence_points(run: Run):
    points = list(run.result.best_value_history)
    if points and points[-1][0] < run.result.evaluations:
        points.append((run.result.evaluations, points[-1][1]))
    return points


def exact_reference(problem, runs):
    if "dp" in runs:
        return runs["dp"].result.total_value, "Dynamic Programming"
    if problem == EXAMPLE_PROBLEM:
        return KNOWN_OPTIMAL_VALUE, "Hand-checked classroom example"
    return None, None


def comparison_rows(problem, runs):
    optimum, reference = exact_reference(problem, runs)
    rows = []
    for key, run in runs.items():
        result = run.result
        gap = optimality_gap(result.total_value, optimum)
        rows.append({
            "Algorithm": SOLVERS[key].label,
            "Method": "Exact reference" if SOLVERS[key].exact else "Heuristic",
            "Value": result.total_value,
            "Weight": result.total_weight,
            "Capacity": problem.capacity,
            "Items": problem.item_count,
            "Utilization (%)": round(100 * result.total_weight / problem.capacity, 3),
            "Budget": run.budget,
            "Evaluations": None if SOLVERS[key].exact else result.evaluations,
            "Infeasible": None if SOLVERS[key].exact else result.infeasible_evaluations,
            "Time (ms)": round(result.elapsed_seconds * 1000, 6),
            "Gap (%)": None if gap is None else round(gap * 100, 6),
            "Exact reference": reference,
            "Seed": run.seed,
        })
    return rows


def comparison_csv(rows) -> str:
    if not rows:
        return ""
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()
