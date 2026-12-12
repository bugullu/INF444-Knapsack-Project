# Knapsack Optimization Lab

## Purpose

The lab links the 0–1 mathematical model, manual packing and real solver decisions in a single Streamlit session. Its audience is a university class learning how constrained search works.

## Architecture

- `app.py` sets up the page, solver availability and sidebar navigation.
- `lab/pages.py` implements the overview, problem builder, comparison and scenario workspaces. `lab/explorer.py` implements runs, replay, the theoretical simulator and A/B experiments.
- `lab/state.py` holds the committed problem, manual selection, settings and completed runs. Applying a different problem invalidates recorded runs and clears manual selections. Editing run settings leaves the prior results visible with a status message.
- `lab/domain.py` validates inputs, builds reproducible instances and calls the shared solver entry points. The availability check uses a one-item problem and a zero heuristic budget. Each real result is validated against the active problem.
- `lab/ui.py`, `lab/charts.py` and `.streamlit/config.toml` provide the shared presentation components, Plotly figures and dark theme.

## Teaching tools

The Problem Builder supports adding, editing and removing items in the table, applying a capacity and generating a seeded instance. Small instances use native clickable item cards. Larger instances use an editable selection column. The capacity container scales each item by its weight and marks any excess beyond the capacity line. The item table exposes value-to-weight ratios while the selection shows the binary vector and feasibility.

The Decision Inspector uses actual annealing trace events. The slider and previous, next and reset controls select a proposal. The inspector displays the recorded move type, previous, candidate, current and best values, temperature, feasibility, probability and random draw where applicable. An overweight candidate is rejected before value scoring, and improving or equal moves require no draw. A vertical cursor in the charts aligns the selected evaluation across current/best value, temperature and move outcomes. The replay readout separates current value from the best feasible value retained. A worsening proposal shows its recorded cutoff and draw on a 0–100% scale. Raw fields are available in a disclosure. The best feasible packing is the final solver result. Step-by-step replay records scalar decisions and does not retain historical item vectors.

The Temperature Simulator calculates exp(−loss / temperature). Its curve is theoretical. The Parameter Playground runs two actual annealing configurations on the same instance with a common seed and maximum budget, and shows how long each search continued.

The Comparison Lab runs available heuristics with a shared maximum budget and seed, with tracing disabled. Convergence ends at each method's last evaluation. Dynamic Programming is an exact reference with separate accounting. It supplies the optimum line and optimality gaps within the table limit. The classroom example also has a disclosed hand-checked optimum, so it can display a gap if Dynamic Programming is unavailable. The CSV contains measurements from validated runs on the active instance. Formal experiments belong to the separate benchmarking work.

## Integration and limits

All four implementations are available. Explorer and Comparison Lab support the five Genetic Algorithm settings. Hill Climbing and Genetic Algorithm expose improvement histories. Detailed decision replay is specific to Simulated Annealing. Unavailable algorithms and solver errors have visible status messages.

The editor supports 250 items and weights, values and capacities up to 1,000,000. The explorer allows up to 3,000 evaluations per run to bound trace memory and browser rendering. The comparison and playground allow up to 10,000 evaluations per heuristic. The exact reference is skipped whenever the estimated table exceeds 1,000,000 cells. Annealing can stop earlier than a configured budget. Session data lives in memory. Replay is manual.

## Live demonstration

1. Install dependencies and launch from the repository root using the Windows commands in the README. Open the local URL printed by Streamlit.
2. Open Problem Builder on the classroom problem. Select items 1 and 3 to show an overweight attempt, then switch to items 1 and 2 to reach value 8.
3. Open Algorithm Explorer, select Simulated Annealing, keep seed 42 and run the solver. In Decision Inspector, advance from evaluation 0 or move the timeline. Compare the current-value line with the best-value line as the solver accepts a temporary loss.
4. Set the simulator to temperature 10 and loss 5, then drop the temperature to 1. Compare the probabilities. Run the default hot and cold configurations in Parameter Playground.
5. Run Comparison Lab and download the actual CSV. Load Tight capacity in Scenario Lab to show why changing the instance clears the previous results.

Codex assisted with the Streamlit implementation, optional trace extension, charts, tests, local verification and documentation from the team's brief.

## UI refinement

The second design pass added native sidebar navigation, a compact overview, proportional packing graphics, a replay decision scale, and a scenario gallery. Codex assisted with the presentation changes, regression tests, and browser verification. Screenshots from the second pass are in `results/application_screenshots_v2/`.
