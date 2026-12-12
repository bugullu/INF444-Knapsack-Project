# Final integration notes

## Local history and ownership

On integration/final-project the starting commit was Burak's 0131d79 (annealing, trace, dashboard, visualizations, tests and technical notes). GitHub heads matched the remote tracking refs, including the shared foundation 32c8dda on feature/model-hill-climbing.

- Merge 6ce549f incorporated origin/main at 8a40711. The app.py conflict kept the full lab. The README conflict kept the lab documentation as a base, then the setup and status were updated for all four solvers and the verified Python 3.13.13 environment. Hadil's actual Hill Climbing and DP files came from main. Copies under algorithms/ replaced the placeholders and matched the root files by SHA-256 before duplicate removal in the follow-up commit.
- Merge f99e09c incorporated Gülşah's e58fdf2 without conflicts, including the GA, benchmark helpers and tests. The shared model and result interfaces are unchanged.
- The previous UI screenshots remain local and untracked. No team branch was changed or pushed.

## Corrections and compatibility

Hill Climbing proposes a random one-bit flip and keeps strict improvements. It silently accepted unsupported settings and non-integer seeds. It now rejects them and takes the normal validation path at zero budget. There are no restart or neighborhood options. Repeated and overweight submissions count. A high-value single item can trap this search.

DP retains the exact prefix table and reconstruction. Direct calls previously bypassed the lab's memory guard. All callers now share the 1,000,000-cell limit on (items + 1) times (capacity + 1). Check exact_cells before running large cases. DP returns zero counters and an empty history. Heuristic-only fields are blank in its comparison CSV row.

GA retains tournament selection, one-point crossover, per-gene mutation and copied elites. Extreme Python integers could overflow float conversion during initialization or rate validation. The bounded ratio and range check now handle them. Both lab workspaces pass the five GA settings separately from annealing. Comparison cards show rejected overweight counts and CSV includes the numeric optimum.

Annealing is unchanged. Its replay test now selects the solver explicitly because Hill Climbing became the first available choice. Only annealing has proposal traces. Comparison uses untraced runs and real improvement histories through the actual last evaluation. Benchmark calls now reject active on_step callbacks to avoid timing the visualization.

## Verification on Windows

From the repository root in PowerShell, with the existing virtual environment, run these commands. Use a fresh dedicated temporary folder if the default Windows Pytest location is inaccessible. Pytest clears an existing --basetemp directory.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest -q -s tests/test_integration.py::test_benchmark_smoke
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8514
```

The integrated suite passed 154 tests in 5.22 seconds with --basetemp=.pytest_cache/check3. Independent subset enumeration verified DP on 17 instances including single items, ties, no fits and all fits. Each heuristic was checked for feasible totals, reproducibility and the exact upper bound at budgets 0, 1 and 57. Other cases cover invalid inputs, repeated submissions, counters, cooling, histories, controls, stale results and exports.

Headless Chrome visited all five pages at 1440 by 960, packed an item, executed all four Explorer methods, advanced replay, opened the simulator, ran A/B and downloaded both comparisons. The Plotly endpoints and exact lines agreed with CSV. The table gives one observed run with default settings, seed 42 and budget 1,000. Times vary and these checks are unsuitable for scientific rankings.

| Items | Method | Value | Weight / capacity | Evaluations | Infeasible | Gap % | ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | Hill Climbing | 6 | 4/5 | 1000 | 665 | 25 | 1.7753 |
| 3 | Annealing | 8 | 5/5 | 688 | 300 | 0 | 1.9024 |
| 3 | GA | 8 | 5/5 | 1000 | 300 | 0 | 5.0184 |
| 3 | DP | 8 | 5/5 | — | — | 0 | 0.0085 |
| 90 | Hill Climbing | 1854 | 831/831 | 1000 | 492 | 40.65 | 13.663 |
| 90 | Annealing | 2762 | 831/831 | 688 | 298 | 11.59 | 11.199 |
| 90 | GA | 2576 | 826/831 | 1000 | 169 | 17.54 | 18.9277 |
| 90 | DP | 3124 | 831/831 | — | — | 0 | 8.7608 |

## Benchmark handover

The small real smoke test used generator seed 404, one instance per setting, solver seeds 11 and 22, and a maximum of 1,000. For 6 items at capacity ratios 0.3 and 0.7 the DP values were 37 and 78. For 12 items they were 98 and 187. HC and GA used 1,000 proposals each, SA used 688. The test verified 24 experiment rows, 12 summaries, raw and summary CSV row counts and five PNGs covering quality, time, gap, peak allocation and infeasible rate. Memory is measured in separate seeded replays. Outputs live in Pytest temporary storage.

Running benchmark.py directly prints mock rows only. The full study has not run. Gülşah should agree on the matrix, replications, solver parameters, seeds and budgets, then build a study runner using test_benchmark_smoke as the API example.

1. Generate instances with generate_problem_suite and save the generation seeds. Compute DP once per eligible instance, storing elapsed time separately and recording skipped IDs. Omit skipped optima from optimal_values.
2. Call run_benchmark_suite with the three heuristic functions, explicit algorithm_parameters, instance_seeds and optimal_values. Keep tracing off. Preserve max_evaluations and evaluations. Summarize each budget and parameter configuration separately because summarize_benchmark_rows groups by instance and algorithm only.
3. Use export_benchmark_csv for raw runs and summaries and save_benchmark_plots for charts in a dedicated results subdirectory per configuration. Review median, IQR, gaps and convergence at common observed checkpoints. Keep mock and smoke data out of the study.

## Report and demonstration

Hadil should review the mathematical model, HC limitations, DP recurrence and complexity, then incorporate the final measurements and limitations in the report. Gülşah should deliver verified study tables and figures. Burak should complete the slides, check the demonstration machine and rehearse the comparison.

Start on Overview. Pack items 1 and 2 in Problem Builder to prove value 8, then show why item 3 alone traps Hill Climbing with seed 42. Select Simulated Annealing and advance to evaluation 2 to inspect a loss. Use the simulator and A/B playground to explain cooling. Show GA settings and DP reconstruction output. Compare at budget 1,000, point out the 688 stop, download CSV, then load Larger random instance in Scenario Lab and repeat.

Codex assisted with the original shared scaffold, documentation, fixtures and tests from the team brief, and with the Streamlit and annealing work described in the technical notes. For integration Codex resolved merges, relocated solvers, corrected validation and safeguards, connected controls, added tests, ran local verification and drafted this handover.
