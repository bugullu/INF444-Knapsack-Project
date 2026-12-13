# 0-1 Knapsack Project

Compare Hill Climbing, Simulated Annealing and a Genetic Algorithm on the 0-1 Knapsack Problem. Each item can be selected once, and the objective is to maximize total value within the weight capacity. Dynamic Programming (DP) will provide exact reference values where feasible.

## Windows setup

Use Python 3.15 or later. From the repository root in PowerShell, run the following commands. Using the environment's Python directly avoids needing to activate it.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m streamlit run app.py
```

In a separate terminal, preview the benchmark fixture with:

```powershell
.\.venv\Scripts\python.exe benchmark.py
```

The project includes the shared problem and result models, common validation and scoring functions, and two implemented algorithms: Hill Climbing and Dynamic Programming (DP). Hill Climbing is used as a heuristic optimization method, while DP provides the exact optimal solution as a reference. Simulated Annealing and the Genetic Algorithm are being developed by the other team members. The Streamlit application and benchmark will be integrated with the algorithms to support the final experimental comparison.

## Project structure and ownership

| Path | Purpose |
| --- | --- |
| `core/` | Shared problem, result and validation contracts |
| `algorithms/` | Four solver entry points |
| `data/` | Example problem, mock results and future inputs |
| `app.py` | Streamlit starter |
| `benchmark.py` | Mock benchmark entry point |
| `tests/` | Correctness tests |
| `results/`, `report/`, `presentation/` | Future experiment outputs and coursework |
| `requirements.txt`, `AGENTS.md` | Python dependencies and development rules |

| Owner | Independent work |
| --- | --- |
| Person 1 | Model the problem mathematically, implement Hill Climbing and DP, and draft the report. |
| Person 2 | Implement Simulated Annealing, build the Streamlit UI with mock results, plan algorithm integration, and prepare the presentation. |
| Person 3 | Implement the Genetic Algorithm, develop benchmarking with mock rows, extend correctness tests, and plan experimental evaluation. |

Once the foundation is shared, each student can work on their own Git branch from the same baseline. Coordinate edits to the shared contracts before updating callers. Person 2 can import `MOCK_RESULTS` in the app. Person 3 can import `mock_benchmark_rows()` to develop tables and plots without invoking unfinished solvers. Keep every mock row out of experimental outputs.

## Shared interfaces

`KnapsackProblem(weights, values, capacity)` takes equally sized, nonempty sequences and a capacity. Each weight, value and capacity is a positive Python integer. The model stores the item data as tuples. Use an integer bit for each item in input order, with 1 meaning selected. Both problem and vector validation raise `ValueError` for invalid lengths or values.

`core.models` provides `validate_problem_inputs(weights, values, capacity)` and `validate_solution(solution, item_count)`. `core.problem` provides `total_weight(problem, solution)`, `total_value(problem, solution)` and `is_feasible(problem, solution)`. Scoring accepts over-capacity vectors so the algorithms can measure them. Feasibility is inclusive of capacity.

Each heuristic takes `(problem, max_evaluations, seed=None, **parameters)` and returns `AlgorithmResult`. The budget is a nonnegative integer. A zero budget returns the all-zero vector with zero evaluations. Use a per-run random generator initialized with the supplied seed. Pass algorithm-specific options by keyword and document them in the corresponding solver when implemented.

`AlgorithmResult` stores the binary `solution`, its `total_weight` and `total_value`, `evaluations`, `infeasible_evaluations`, `elapsed_seconds`, and `best_value_history`. Call `result.validate_for(problem)` before returning from each solver and when consuming results. Measure elapsed wall-clock time with `time.perf_counter()` around the solver, including initialization and final solution construction.

### Heuristic evaluation rules

1. Start with the known feasible all-zero vector and history `((0, 0),)`. This baseline costs zero evaluations.
2. Count each submitted candidate once when it is scored or checked for capacity for a search decision. Count initial population members, duplicates, cached scores used for a new candidate submission, and candidates rejected for exceeding capacity. Checking feasibility and scoring the same submission together costs one evaluation. Each over-capacity submission also increments `infeasible_evaluations`.
3. Internal operations such as copying, mutation and selecting parents using scores already recorded cost zero. If a repair step checks a candidate's capacity for a search decision, count that check. If it then submits a changed vector, count the changed vector separately. Final result validation costs zero evaluations.
4. Stop submitting candidates at the budget, including partway through a batch if needed. Record `(cumulative_evaluations, best_feasible_value)` on each strict improvement. For plots, carry the last recorded value forward up to the run's evaluation count. Return the best feasible vector seen, retaining the first vector on a value tie.

`dynamic_programming(problem)` returns the same result type without a seed or heuristic budget. A DP state update is different from a candidate evaluation. Use zero for both evaluation counters and an empty history to indicate that these metrics are inapplicable. Validate the reconstructed vector and report elapsed time and exact value.

The example uses weights `(2, 3, 4)`, values `(3, 5, 6)` and capacity 5. The optimum is `(1, 1, 0)` with weight 5 and value 8. The third item can only be taken alone and is worth 6. The other feasible subsets are worth at most 5.

## Proposed experimental comparison

- Use the same problem instances and candidate budgets for all heuristics. Vary item counts and capacity tightness, and include multiple instances for each setting.
- Set parameter choices before final runs. Record instance identifiers, generation seeds, solver seeds, parameters, budgets and machine details. Repeat each stochastic solver with the same list of seeds.
- Report best feasible value, median and interquartile range across runs, elapsed time and infeasible rate when evaluations are positive. Compare best-so-far values at shared evaluation checkpoints and report evaluation counts for early stops.
- Where DP is feasible, report the relative optimality gap as `(optimum - heuristic_value) / optimum` for positive optima. For optimum zero, a correct feasible result has gap zero. Record instances skipped by DP and keep gaps unavailable for them. Report DP runtime separately from heuristic budget curves.
- Save real runs in `results/` once the algorithms are implemented. All timings, evaluation counts and histories in the mock fixture are synthetic.
