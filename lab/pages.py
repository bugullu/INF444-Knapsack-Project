"""Overview, instance construction, scenarios and comparison pages."""

from html import escape

import pandas as pd
import streamlit as st

from data.example import EXAMPLE_PROBLEM, KNOWN_OPTIMAL_SOLUTION, KNOWN_OPTIMAL_VALUE
from lab.charts import comparison_bars, convergence
from lab.domain import (
    DP_CELL_LIMIT, MAX_BUDGET, MAX_ITEMS, MAX_NUMBER, SOLVERS, comparison_csv,
    comparison_rows, create_problem, exact_cells, exact_reference, generate_problem,
    manual_solution, run_comparison, scenarios, validate_settings,
)
from lab.state import genetic_controls, annealing_controls, remember, run_inputs, set_problem
from lab.ui import heading, item_rows, navigate, packing_panel, plot, readout, weight_container


def overview(problem, statuses):
    heading("Knapsack Optimization Lab", "Build an instance, test a packing, and inspect how the search makes decisions.")
    state = st.session_state
    known = []
    if problem == EXAMPLE_PROBLEM:
        known.append((KNOWN_OPTIMAL_VALUE, KNOWN_OPTIMAL_SOLUTION, "Exact · hand enumeration"))
    recent = []
    if state.explorer_run:
        recent.append(state.explorer_run)
    if state.comparison_run:
        recent.extend(state.comparison_run[2].items())
    if state.playground_run:
        recent.extend(("annealing", run) for run in state.playground_run[-1])
    for key, run in recent:
        source = "Exact · Dynamic Programming" if SOLVERS[key].exact else f"Heuristic · {SOLVERS[key].label}"
        known.append((run.result.total_value, run.result.solution, source))
    manual, manual_weight, manual_value = manual_solution(problem, state.selected_items)
    if state.selected_items and manual_weight <= problem.capacity:
        known.append((manual_value, manual, "Feasible manual packing"))

    left, right = st.columns([1.85, 1], gap="medium")
    with left, st.container(border=True):
        st.subheader(state.problem_label)
        best, bits, source = max(known, key=lambda item: (item[0], item[2].startswith("Exact")),
                                 default=(None, (0,) * problem.item_count, "No feasible packing recorded"))
        selected_weight = sum(weight * bit for weight, bit in zip(problem.weights, bits))
        readout([("Problem items", problem.item_count, ""), ("Capacity", f"{problem.capacity:,}", ""),
                 ("Available value", f"{sum(problem.values):,}", ""),
                 ("Best known value", "—" if best is None else f"{best:,}", "lab-best")])
        st.caption(source)
        weight_container(problem, bits, selected_weight)
        for col, page, label in zip(
            st.columns(3), ("Problem Builder", "Algorithm Explorer", "Comparison Lab"),
            ("Build problem", "Run solver", "Compare runs"),
        ):
            col.button(label, on_click=navigate, args=(page,), width="stretch",
                       type="primary" if page == "Algorithm Explorer" else "secondary")
    with right, st.container(border=True):
        st.subheader("Solver availability")
        for key, solver in SOLVERS.items():
            status = statuses[key]
            css = "lab-positive" if status == "Available" else ""
            st.markdown(
                f'<div class="lab-method"><span class="lab-dot" style="background:{solver.color}"></span>'
                f'<b>{solver.label}</b><span class="lab-status {css}">{status}</span></div>',
                unsafe_allow_html=True,
            )
        if recent:
            key, run = recent[0]
            result = run.result
            st.markdown("**Completed run**")
            st.caption(f"{SOLVERS[key].label} · value {result.total_value:,} · " +
                       (f"{result.evaluations:,} evaluations" if run.budget is not None else "exact reference"))
        else:
            st.caption("Run a solver to see its measurements here.")
    with st.expander("Optimization objective"):
        st.latex(r"\max \sum_i v_i x_i \qquad \sum_i w_i x_i \le C, \quad x_i \in \{0,1\}")


def toggle_item(index):
    selected = set(st.session_state.selected_items)
    selected.symmetric_difference_update({index})
    st.session_state.selected_items = sorted(selected)


def manual_controls(problem):
    state = st.session_state
    if problem.item_count <= 9:
        columns = st.columns(min(problem.item_count, 3), gap="small")
        for index, (weight, value) in enumerate(zip(problem.weights, problem.values)):
            selected = index in state.selected_items
            css = "lab-selected" if selected else "lab-idle"
            with columns[index % len(columns)], st.container(border=True):
                st.markdown(
                    f'<div class="lab-value"><span class="lab-item-title">Item {index + 1}</span>'
                    f'<span class="{css}">{"Selected" if selected else "Available"}</span></div>'
                    f'<div class="lab-item-data">Weight {weight:,} · Value {value:,}</div>',
                    unsafe_allow_html=True,
                )
                st.button(f'{"Remove" if selected else "Pack"} item {index + 1}',
                          key=f"pack_item_{index}", type="primary" if selected else "secondary",
                          width="stretch", on_click=toggle_item, args=(index,))
    else:
        bits, _, _ = manual_solution(problem, state.selected_items)
        table = pd.DataFrame(item_rows(problem, bits))[["Selected", "Item", "Weight", "Value", "Value / weight"]]
        edited = st.data_editor(table, hide_index=True, width="stretch", height=305,
                                disabled=["Item", "Weight", "Value", "Value / weight"],
                                key=f"packing_grid_{state.problem_revision}")
        state.selected_items = [index for index, selected in enumerate(edited["Selected"]) if selected]


def builder(problem):
    heading("Problem Builder", "Pack the active instance by hand, or edit its weights, values and capacity.")
    state = st.session_state
    st.caption(f"{state.problem_label} · {problem.item_count:,} items · capacity {problem.capacity:,}")
    choose, inspect = st.columns([1.3, 1], gap="medium")
    with choose:
        st.subheader("Available items")
        manual_controls(problem)
    with inspect, st.container(border=True):
        st.subheader("Manual packing")
        bits, weight, value = manual_solution(problem, state.selected_items)
        packing_panel(problem, bits, weight, value)
        if problem == EXAMPLE_PROBLEM:
            st.caption("Verified optimum · 8 by hand enumeration")
        if state.explorer_run:
            key, run = state.explorer_run
            st.caption(f"Solver packing · {SOLVERS[key].label} · value {run.result.total_value:,}")
    st.subheader("Instance editor")
    edit, generate = st.tabs(["Edit items", "Generate an instance"])
    with edit:
        revision = state.problem_revision
        with st.form(f"problem_form_{revision}"):
            capacity = st.number_input("Knapsack capacity", min_value=1, max_value=MAX_NUMBER,
                                       value=problem.capacity, step=1)
            table = pd.DataFrame({"Weight": problem.weights, "Value": problem.values})
            edited = st.data_editor(
                table, num_rows="dynamic", hide_index=True, width="stretch",
                column_config={
                    key: st.column_config.NumberColumn(key, required=True, min_value=1,
                                                       max_value=MAX_NUMBER, step=1)
                    for key in table.columns
                }, key=f"item_editor_{revision}",
            )
            apply = st.form_submit_button("Apply problem", type="primary")
        if apply:
            try:
                new_problem = create_problem(edited.to_dict("records"), capacity)
            except ValueError as exc:
                st.error(str(exc))
            else:
                if new_problem != problem:
                    set_problem(state, new_problem, "Custom problem")
                    st.rerun()
                st.info("The editor matches the active problem.")
        if st.button("Load classroom example"):
            set_problem(state, EXAMPLE_PROBLEM, "Classroom example", replace_inputs=True)
            st.rerun()
    with generate:
        left, center, right = st.columns(3)
        with left:
            size = remember(st.number_input, "Random item count", "random_size", 12,
                            min_value=1, max_value=MAX_ITEMS, step=1)
        with center:
            seed = remember(st.number_input, "Instance seed", "instance_seed", 2026,
                            min_value=0, max_value=2_147_483_647, step=1)
        with right:
            share = remember(st.slider, "Capacity share (%)", "random_share", 42,
                             min_value=1, max_value=100,
                             help="Capacity is this share of total generated weight.")
        if st.button("Generate problem", type="primary"):
            set_problem(state, generate_problem(size, seed, share / 100), f"Random instance · seed {seed}",
                        replace_inputs=True)
            st.rerun()
    with st.expander("Item weights, values and ratios"):
        st.dataframe(item_rows(problem), hide_index=True, width="stretch",
                     height=min(275, 40 + 35 * problem.item_count))
    with st.expander("Mathematical model"):
        st.markdown("For each item, choose a binary decision xᵢ. The objective maximizes total value under the weight constraint.")
        st.latex(r"\max \sum_i v_i x_i \qquad \sum_i w_i x_i \le C, \quad x_i \in \{0,1\}")


def scenario_lab():
    heading("Scenario Lab", "Load reproducible instances that isolate different knapsack challenges.")
    columns = st.columns(2, gap="medium")
    for index, (title, (problem, description)) in enumerate(scenarios().items()):
        active = st.session_state.problem_label == title and st.session_state.problem == problem
        share = problem.capacity / sum(problem.weights)
        with columns[index % len(columns)], st.container(border=True):
            st.markdown(
                f'<div class="lab-value"><strong>{escape(title)}</strong>'
                f'<span class="lab-selected">{"Active" if active else ""}</span></div>',
                unsafe_allow_html=True,
            )
            st.caption(f"{problem.item_count} items · capacity {problem.capacity}")
            st.write(description)
            st.progress(min(1.0, share), text=f"Capacity covers {share:.0%} of total item weight")
            if st.button(f"Load {title}", key=f"scenario_{index}", width="stretch", disabled=active):
                set_problem(st.session_state, problem, title, replace_inputs=True)
                st.rerun()


def comparison(problem, statuses):
    heading("Comparison Lab", "Run available algorithms on one instance, with a shared budget and seed for the heuristics.")
    ready = tuple(key for key, status in statuses.items() if status == "Available")
    blocked = exact_cells(problem) > DP_CELL_LIMIT
    keys = tuple(key for key in ready if key != "dp" or not blocked)
    st.caption(" · ".join(f"{solver.label}: {statuses[key]}" for key, solver in SOLVERS.items()))
    if blocked:
        st.warning(f"Dynamic Programming safeguard · {exact_cells(problem):,} cells exceeds the {DP_CELL_LIMIT:,}-cell limit.")
    with st.container(border=True):
        fields, action = st.columns([3, 1], vertical_alignment="bottom")
        with fields:
            budget, seed = run_inputs("comparison", MAX_BUDGET)
        with action:
            pressed = st.button("Run comparison", type="primary", disabled=not keys, width="stretch")
        with st.expander("Solver settings and exact reference"):
            st.markdown("**Simulated Annealing**")
            annealing = annealing_controls("comparison")
            st.markdown("**Genetic Algorithm**")
            genetic = genetic_controls(problem)
            settings = (annealing, genetic)
            st.caption("Dynamic Programming uses capacity states. The heuristic evaluation budget does not apply.")
        if pressed:
            try:
                if "annealing" in keys:
                    validate_settings(annealing)
            except ValueError as exc:
                st.error(str(exc))
            else:
                with st.spinner("Running available methods…"):
                    runs, issues = run_comparison(problem, budget, seed, annealing, keys, genetic)
                st.session_state.comparison_run = (budget, seed, runs, issues, settings)

    saved = st.session_state.comparison_run
    if not saved:
        st.info("Run a comparison to populate the charts and CSV export.")
        return
    saved_budget, saved_seed, runs, issues, saved_settings = saved
    if (saved_budget, saved_seed, saved_settings) != (budget, seed, settings):
        st.info("Settings have changed. Charts and export still show the completed comparison.")
    st.caption(f"Completed run · budget {saved_budget:,} · seed {saved_seed}")
    for key, issue in issues.items():
        st.warning(f"{SOLVERS[key].label} · {issue}")
    if not runs:
        st.info("This attempt produced no validated results.")
        return
    for key, run in runs.items():
        if run.budget is not None and run.result.evaluations < run.budget:
            st.caption(f"{SOLVERS[key].label} stopped after {run.result.evaluations:,} of {run.budget:,} evaluations.")
    optimum, reference = exact_reference(problem, runs)
    series = [(SOLVERS[key].label, run, SOLVERS[key].color)
              for key, run in runs.items() if key != "dp"]
    if len(series) == 1:
        st.caption("One heuristic is available. A ranking requires multiple heuristics.")
    if optimum is not None and any(run.result.total_value > optimum for run in runs.values()):
        st.warning("A heuristic exceeded the exact reference. Check the solver implementations before interpreting gaps.")
    rows = comparison_rows(problem, runs)
    for column, (key, run), row in zip(st.columns(len(runs)), runs.items(), rows):
        with column, st.container(border=True):
            solver = SOLVERS[key]
            result = run.result
            st.markdown(
                f'<div class="lab-method"><span class="lab-dot" style="background:{solver.color}"></span>'
                f'<b>{solver.label}</b></div>', unsafe_allow_html=True,
            )
            st.caption("Exact reference · feasible" if solver.exact else "Validated feasible packing")
            gap = row["Gap (%)"]
            readout([("Best value", result.total_value, "lab-best"),
                     ("Gap", "—" if gap is None else f"{gap:.2f}%", ""),
                     ("Runtime", f"{result.elapsed_seconds * 1000:.2f} ms", ""),
                     ("Capacity used", f"{row['Utilization (%)']:.1f}%", "")])
            if run.budget is not None:
                st.caption(f"Infeasible candidates {result.infeasible_evaluations:,}")
                utilization = result.evaluations / run.budget if run.budget else 0
                st.progress(utilization, text=f"{result.evaluations:,} / {run.budget:,} evaluations · {utilization:.0%} of budget")
            else:
                st.caption("Evaluated as an exact solver without a heuristic budget.")
    if series:
        st.subheader("Convergence")
        if reference:
            st.caption(f"Exact reference · {reference} · value {optimum:,}")
        plot(convergence(series, optimum, reference), "comparison_convergence")
    heuristics = {key: run for key, run in runs.items() if not SOLVERS[key].exact}
    if len(heuristics) > 1:
        left, right = st.columns(2)
        with left:
            st.subheader("Solution quality")
            plot(comparison_bars(heuristics), "comparison_quality")
        with right:
            st.subheader("Runtime")
            plot(comparison_bars(heuristics, runtime=True), "comparison_runtime")
    with st.expander("Run measurements"):
        displayed = pd.DataFrame(rows).rename(columns={"Items": "Problem items", "Infeasible": "Infeasible evaluations"})
        displayed.insert(displayed.columns.get_loc("Problem items") + 1, "Selected items",
                         [sum(run.result.solution) for run in runs.values()])
        st.dataframe(displayed, hide_index=True, width="stretch", column_config={
            "Time (ms)": st.column_config.NumberColumn("Time (ms)", format="%.2f"),
            "Gap (%)": st.column_config.NumberColumn("Gap (%)", format="%.2f"),
            "Utilization (%)": st.column_config.NumberColumn("Capacity used (%)", format="%.1f"),
        })
    st.download_button("Download comparison CSV", comparison_csv(rows),
                       file_name="knapsack-comparison.csv", mime="text/csv")
