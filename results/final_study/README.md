# Final benchmark study

This folder contains the real final study, not UI mock rows or the earlier integration smoke test.

## Design

- Item counts: (20, 50, 100, 150)
- Nominal capacity ratios: (0.3, 0.5, 0.7)
- Independent instances per setting: 3
- Problem generator seed: 20261214
- Solver seeds: (11, 22, 33)
- Heuristic budget: 1,000 candidate evaluations per run
- Problem instances: 36; heuristic runs: 324 (108 per algorithm); DP references: 36
- Instance weights: uniformly sampled integers in [1, 20]; values in [1, 30].

## Configuration

GA uses population 40, crossover 0.8, mutation 1/n, tournament size 3 and elitism 1. A separate GA pilot tested three configurations on 18 pilot instances and five solver seeds (90 runs/configuration); the balanced setting had the lowest mean gap and highest exact-optimum rate. SA uses geometric cooling with initial temperature 10, rate 0.993 and stopping temperature 1e-9 so it reaches the shared budget.

## Measurement

The three heuristics receive the same instances, solver seeds and candidate-evaluation budget. Runtime comes from untraced runs. Memory is Python `tracemalloc` peak allocation from one separate deterministic replay at seed 11 per instance and algorithm (36 samples per heuristic). The other raw run rows have a blank memory field. These numbers are not whole-process RSS. DP runs once per instance as the exact reference and is not budget-matched to the heuristics. DP timing is untraced and memory is collected through a separate traced replay.

The recorded environment is Python 3.13.5, Linux x86-64, with 5 logical CPUs reported. Runtime measurements are environment-dependent. All returned heuristic solutions passed the shared feasibility and total checks. The `infeasible_rate` metric counts rejected candidate proposals, not invalid returned solutions.

## Files

- `raw_heuristic_runs.csv`: individual heuristic runs and best-value histories.
- `instance_seed_summaries.csv`: per-instance summaries across solver seeds.
- `dynamic_programming_reference.csv`: exact DP value, runtime, memory and table size.
- `comparison_by_size_and_capacity.csv`: aggregate comparison by item count and capacity ratio, including DP references.
- `convergence_checkpoints.csv`: best-so-far quality at every 50 evaluations.
- `ga_parameter_pilot_raw.csv` / `ga_parameter_pilot_summary.csv`: GA parameter pilot.
- `study_metadata.json`: complete configuration, environment and output manifest.
- `experimental_results_fr.md`: French report-ready methodology/results draft.
- `summary_tr.md`: Turkish handover summary.
- `plots/`: comparison, memory, timing, infeasibility and convergence charts.
