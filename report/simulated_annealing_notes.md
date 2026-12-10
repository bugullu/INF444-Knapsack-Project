# Simulated Annealing for 0-1 Knapsack

Simulated Annealing searches between nearby binary solutions. A move that temporarily reduces value can take the search out of a local optimum and make a better combination reachable. This is useful when a full knapsack must give up one or more items before it can add a better combination. The solver keeps the highest-value feasible solution it has seen throughout the search.

## State, neighborhood and feasibility

The run starts with the all-zero vector at evaluation 0. A proposal flips one uniformly chosen bit to add or remove an item. On 25% of proposals when the current vector contains both a 1 and a 0, the solver instead uniformly chooses one selected item and one unselected item and swaps them. When no swap is possible, it flips a bit. Flips let the number of selected items change and can reach every feasible vector through the empty knapsack. A swap can replace an item in one move and avoid the intermediate value loss of removing it first.

Each proposal counts once, including duplicates and overweight candidates. An overweight proposal increments the infeasible counter, leaves the current solution in place and still cools the run. A feasible candidate is scored by summing its item values. At finish, the shared validator recomputes the returned vector's weight and value and checks capacity.

## Acceptance, cooling and stopping

For a feasible proposal, let Δ = candidate value − current value and let T be the temperature used for that evaluation. The acceptance probability is 1 for Δ ≥ 0 and exp(Δ/T) for Δ < 0. For a loss, the solver accepts if a uniform draw from [0, 1) is smaller than that probability. A loss of 5 has about a 61% acceptance probability at T = 10 and less than 1% at T = 1. A per-run random generator makes the search reproducible with the same seed and settings. Wall-clock time can vary between runs.

With initial temperature T₀, rate r, and k completed evaluations, the geometric schedule uses T₀ × rᵏ. The linear schedule uses T₀ × (1 − k × (1 − r)). The run stops before proposing once it reaches its evaluation budget or the temperature is at or below the stopping threshold. Each strict improvement adds an evaluation-indexed entry to the shared best-value history. A tie preserves the first best vector.

| Keyword | Default | Rationale |
| --- | --- | --- |
| `initial_temperature` | `10.0` | Allows some losses of several value units on the example problem. |
| `cooling_rate` | `0.99` | Reduces the geometric temperature by 1% per evaluation. |
| `cooling_schedule` | `"geometric"` | Reduces temperature gradually. Use `"linear"` for an absolute decrement per evaluation. |
| `stopping_temperature` | `0.01` | For integer losses, worsening moves are effectively impossible near this threshold. |

The defaults allow about 688 evaluations if the budget permits. Temperature is in objective-value units, so a starting temperature of 10 can be too cold when typical losses are much larger. For a representative loss L and target initial acceptance probability p, use T₀ = −L / ln(p) as a starting point. When planning comparisons, choose the cooling rate and threshold to suit the intended budget, and record actual evaluations when a run cools early.

## Cost and limitations

For n items, E actual evaluations and H history entries including the baseline, time is O((E + 1)n) under ordinary fixed-cost arithmetic. Each proposal copies the bit vector, may scan it for swap indices, and checks weight and value with the shared linear helpers. Final validation also scans the vector. Space is O(n + H) for working vectors, swap lists and stored improvement history. The solver emits at most one trace event at a time. A callback that retains every event adds O(E) caller storage, and callback time is included in the reported elapsed time. The elapsed reading precedes final result packaging and validation.

The heuristic can miss the optimum. Its effectiveness depends on the seed, budget, value scale and cooling schedule. Swaps help with one-for-one replacements. Better packings may require several moves, and a tight capacity can consume a substantial share of the budget on infeasible proposals.

## Visualization

Pass `on_step=steps.append` to collect `AnnealingStep` records while keeping the same `AlgorithmResult` return value. Plot temperature against evaluation on one axis and current and best value on a separate value plot. Both value series start at zero. The temperature on evaluation 1 is the initial temperature. Add outcome markers for accepted improving, equal and worsening moves, plus rejected worsening and infeasible proposals. The current and best fields are post-decision values, and infeasible proposals carry a candidate weight but no candidate value. Leave the callback unset for timed benchmark runs.

## Preliminary verification

These 18 diagnostic runs used seeds 0, 1 and 2, a budget of 60 proposals per run, and stopping temperature 0.01. Independent subset enumeration found optimum 8 for the shared example and 32 for an eight-item instance with weights (6, 5, 9, 4, 3, 7, 2, 8), values (13, 10, 19, 8, 6, 15, 3, 14), and capacity 15. Each list is in seed order.

| Instance | Schedule, initial temperature, rate | Best values | Evaluations | Infeasible proposals | Accepted worsening, total |
| --- | --- | --- | --- | --- | --- |
| Shared example | Geometric, 0.1, 0.99 | 6, 8, 8 | 60, 60, 60 | 28, 29, 27 | 0 |
| Shared example | Geometric, 10, 0.99 | 8, 8, 8 | 60, 60, 60 | 23, 14, 29 | 33 |
| Shared example | Linear, 10, 0.8 | 6, 8, 5 | 5, 5, 5 | 3, 0, 2 | 0 |
| Eight-item | Geometric, 0.1, 0.99 | 31, 28, 32 | 60, 60, 60 | 30, 33, 30 | 0 |
| Eight-item | Geometric, 10, 0.99 | 31, 30, 32 | 60, 60, 60 | 28, 28, 29 | 22 |
| Eight-item | Linear, 10, 0.8 | 29, 27, 32 | 5, 5, 5 | 0, 0, 0 | 0 |

The cold runs illustrate behavior with little opportunity to accept losses. The default runs show the search accepting losses while preserving its best feasible value. The linear schedule hit its threshold after five evaluations. The low sample count and unequal realized budgets limit these observations to preliminary verification. The scientific comparison is future work.

Codex assisted with implementation, tests, diagnostic runs and this note from the team's brief.
