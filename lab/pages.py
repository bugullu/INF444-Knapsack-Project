"""Overview, instance construction, scenarios and comparison pages."""

from html import escape

import pandas as pd
import streamlit as st

from lab.i18n import dimensions, error_text, french, number, problem_name, tr

from data.example import EXAMPLE_PROBLEM, KNOWN_OPTIMAL_SOLUTION, KNOWN_OPTIMAL_VALUE
from lab.charts import comparison_bars, convergence
from lab.domain import (
    DP_CELL_LIMIT, MAX_BUDGET, MAX_ITEMS, MAX_NUMBER, SOLVERS, comparison_csv,
    comparison_rows, create_problem, exact_cells, exact_reference, generate_problem,
    manual_solution, run_comparison, scenarios, validate_settings,
)
from lab.figure import packing_figure
from lab.research import load_study, summarize
from lab.state import annealing_controls, genetic_controls, remember, run_inputs, set_problem
from lab.ui import ITEM_COLORS, display_table, heading, item_rows, navigate, packing_panel, plot, weight_container


def overview(problem, statuses):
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
        source = "Exact · Dynamic Programming" if SOLVERS[key].exact else f"{tr('Heuristic')} · {tr(SOLVERS[key].label)}"
        known.append((run.result.total_value, run.result.solution, source))
    manual, manual_weight, manual_value = manual_solution(problem, state.selected_items)
    if state.selected_items and manual_weight <= problem.capacity:
        known.append((manual_value, manual, "Feasible manual packing"))

    st.markdown(
        f'<div class="hero"><div><div class="eyebrow">{tr("0–1 Knapsack &nbsp; / &nbsp; Interactive lab")}</div>'
        f'<h1>{tr("Limited space.")}<br><em>{tr("Maximum value.")}</em></h1>'
        f'<p>{tr("Each item goes in once or stays out. Which combination gives the highest value without exceeding the weight limit?")}</p>'
        f'</div>{packing_figure()}</div>',
        unsafe_allow_html=True)
    for col, page, label in zip(st.columns(3), ("Problem Builder", "Algorithm Explorer", "Comparison Lab"),
                                ("Build a problem", "Explore algorithms", "Compare strategies")):
        col.button(tr(label), on_click=navigate, args=(page,), width="stretch",
                   type="primary" if page == "Algorithm Explorer" else "secondary")
    descriptions = {
        "hill": "Flip one choice at a time. Keep only improvements.",
        "annealing": "Accept an occasional loss to escape a local optimum.",
        "genetic": "Combine and mutate packings across generations.",
        "dp": "Find the exact optimum by solving smaller capacities.",
    }
    methods = "".join(
        f'<article style="--ink:{solver.color}"><b>{tr(solver.label)}</b>'
        f'<p>{tr(descriptions[key] if statuses[key] == "Available" else statuses[key])}</p></article>'
        for key, solver in SOLVERS.items())
    st.markdown(f'<div class="method-list">{methods}</div>', unsafe_allow_html=True)
    try:
        runs, _ = load_study()
        gap = summarize(runs).loc["Simulated Annealing", "gap"]
    except (OSError, ValueError, KeyError):
        st.caption(tr("Study data unavailable."))
    else:
        with st.container(key="study_link"):
            text, link = st.columns([3, 1], vertical_alignment="center")
            highlight = tr("Across 36 problems, <b>Simulated Annealing</b> finished <b>{:.2f}%</b> below the optimum on average.", gap)
            text.markdown(f'<div class="eyebrow">{tr("From the final study")}</div>{highlight}', unsafe_allow_html=True)
            link.button(tr("Research findings"), on_click=navigate, args=("Research Results",), width="stretch")
    with st.expander(f"{tr('Active problem')} · {problem_name(state.problem_label)}"):
        if known:
            best, bits, source = max(known, key=lambda item: (item[0], item[2].startswith("Exact")))
            st.write(f"{tr('Best known value')} {number(best, ',')} · {tr(source)}")
            weight_container(problem, bits, sum(weight * bit for weight, bit in zip(problem.weights, bits)))
        st.write(f"{tr('Total available value')} {number(sum(problem.values), ',')}")
        if recent:
            key, run = recent[0]
            st.caption(f"{tr(SOLVERS[key].label)} · {tr('value')} {number(run.result.total_value, ',')}")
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
            with columns[index % len(columns)], st.container(key=f"piece_{index}_{int(selected)}"):
                st.markdown(
                    f'<div class="lab-value"><span class="item-chip" style="--ink:{ITEM_COLORS[index % 4]}">{index + 1:02}</span>'
                    f'<span class="{css}">{tr("Selected" if selected else "Available")}</span></div>'
                    f'<div class="lab-item-data">{tr("Weight")} <b>{number(weight, ",")}</b><br>{tr("Value")} <b>{number(value, ",")}</b></div>',
                    unsafe_allow_html=True,
                )
                st.button(tr("Remove item {}" if selected else "Pack item {}", index + 1),
                          key=f"pack_item_{index}", type="primary" if selected else "secondary",
                          width="stretch", on_click=toggle_item, args=(index,))
    else:
        bits, _, _ = manual_solution(problem, state.selected_items)
        table = pd.DataFrame(item_rows(problem, bits))[["Selected", "Item", "Weight", "Value", "Value / weight"]]
        edited = st.data_editor(table, hide_index=True, width="stretch", height=305,
                                column_config={key: tr(key) for key in table.columns},
                                disabled=["Item", "Weight", "Value", "Value / weight"],
                                key=f"packing_grid_{state.problem_revision}")
        state.selected_items = [index for index, selected in enumerate(edited["Selected"]) if selected]


def builder(problem):
    heading(tr("Problem Builder"), tr("Pack the active instance by hand, or edit its weights, values and capacity."))
    state = st.session_state
    st.caption(f"{problem_name(state.problem_label)} · {dimensions(problem)}")
    choose, inspect = st.columns([1.1, 1] if french() else [1.18, 1], gap="medium")
    with choose:
        st.subheader(tr("Choose your items"))
        manual_controls(problem)
    with inspect, st.container(key="manual"):
        st.subheader(tr("Manual packing"))
        bits, weight, value = manual_solution(problem, state.selected_items)
        packing_panel(problem, bits, weight, value)
        if problem == EXAMPLE_PROBLEM:
            st.caption(tr("Verified optimum · 8 by hand enumeration"))
        if state.explorer_run:
            key, run = state.explorer_run
            st.caption(f"{tr('Solver packing')} · {tr(SOLVERS[key].label)} · {tr('value')} {number(run.result.total_value, ',')}")
    st.subheader(tr("Instance editor"))
    edit, generate = st.tabs([tr("Edit items"), tr("Generate an instance")])
    with edit:
        revision = state.problem_revision
        with st.form(f"problem_form_{revision}"):
            capacity = st.number_input(tr("Knapsack capacity"), min_value=1, max_value=MAX_NUMBER,
                                       value=problem.capacity, step=1, key=f"capacity_{revision}")
            table = pd.DataFrame({"Weight": problem.weights, "Value": problem.values})
            edited = st.data_editor(
                table, num_rows="dynamic", hide_index=True, width="stretch",
                column_config={
                    key: st.column_config.NumberColumn(tr(key), required=True, min_value=1,
                                                       max_value=MAX_NUMBER, step=1)
                    for key in table.columns
                }, key=f"item_editor_{revision}",
            )
            apply = st.form_submit_button(tr("Apply problem"), type="primary")
        if apply:
            try:
                new_problem = create_problem(edited.to_dict("records"), capacity)
            except ValueError as exc:
                st.error(error_text(exc))
            else:
                if new_problem != problem:
                    set_problem(state, new_problem, "Custom problem")
                    st.rerun()
                st.info(tr("The editor matches the active problem."))
        if st.button(tr("Load classroom example")):
            set_problem(state, EXAMPLE_PROBLEM, "Classroom example", replace_inputs=True)
            st.rerun()
    with generate:
        left, center, right = st.columns(3)
        with left:
            size = remember(st.number_input, tr("Random item count"), "random_size", 12,
                            min_value=1, max_value=MAX_ITEMS, step=1)
        with center:
            seed = remember(st.number_input, tr("Instance seed"), "instance_seed", 2026,
                            min_value=0, max_value=2_147_483_647, step=1)
        with right:
            share = remember(st.slider, tr("Capacity share (%)"), "random_share", 42,
                             min_value=1, max_value=100,
                             help=tr("Capacity is this share of total generated weight."))
        if st.button(tr("Generate problem"), type="primary"):
            set_problem(state, generate_problem(size, seed, share / 100), f"Random instance · seed {seed}",
                        replace_inputs=True)
            st.rerun()
    with st.expander(tr("Item weights, values and ratios")):
        display_table(item_rows(problem), hide_index=True, width="stretch",
                     height=min(275, 40 + 35 * problem.item_count))
    with st.expander(tr("Mathematical model")):
        st.markdown(tr("For each item, choose a binary decision xᵢ. The objective maximizes total value under the weight constraint."))
        st.latex(r"\max \sum_i v_i x_i \qquad \sum_i w_i x_i \le C, \quad x_i \in \{0,1\}")


def scenario_lab():
    heading(tr("Scenario Lab"), tr("Load reproducible instances that isolate different knapsack challenges."))
    prompts = (
        "Can a single flip escape item 3?", "Which search rejects the most proposals?",
        "How quickly does each method pack every item?", "Can the search recover the best pair?",
        "What does a fixed budget buy at scale?", "Can search distinguish similar value densities?",
        "Can annealing leave the two-item trap?",
    )
    columns = st.columns(2, gap="medium")
    for index, (title, (problem, description)) in enumerate(scenarios().items()):
        active = st.session_state.problem_label == title and st.session_state.problem == problem
        share = problem.capacity / sum(problem.weights)
        color = "#2DD4BF" if active else "#577596"
        with columns[index % 2], st.container(key=f"scenario_card_{index}"):
            st.markdown(
                f'<div class="scenario" style="--ink:{color}"><div class="lab-value">'
                f'<strong>{escape(tr(title))}</strong><span class="lab-selected">{tr("● Active") if active else ""}</span></div>'
                f'<p>{tr(prompts[index])}</p><div class="ruler"><i style="width:{share:.3%}"></i></div>'
                f'<div class="lab-fig-label">{dimensions(problem)} '
                f'<span>{number(share, ".0%")} {tr("of total weight")}</span></div></div>', unsafe_allow_html=True)
            with st.expander(tr("Experiment notes")):
                st.write(tr(description))
            if st.button(tr("Load {}", tr(title)), key=f"scenario_{index}", width="stretch", disabled=active):
                set_problem(st.session_state, problem, title, replace_inputs=True)
                st.rerun()


def comparison(problem, statuses):
    heading(tr("Comparison Lab"), tr("Run available algorithms on one instance, with a shared budget and seed for the heuristics."))
    ready = tuple(key for key, status in statuses.items() if status == "Available")
    blocked = exact_cells(problem) > DP_CELL_LIMIT
    keys = tuple(key for key in ready if key != "dp" or not blocked)
    for key, status in statuses.items():
        if status != "Available":
            st.warning(f"{tr(SOLVERS[key].label)} · {tr(status)}")
    if blocked:
        st.warning(tr("Dynamic Programming safeguard · {:,} cells exceeds the {:,}-cell limit.", exact_cells(problem), DP_CELL_LIMIT))
    with st.container():
        fields, options, action = st.columns([2.6, 1.2, 1] if french() else [2.6, 1, 1], vertical_alignment="bottom")
        with fields:
            budget, seed = run_inputs("comparison", MAX_BUDGET)
        with action:
            pressed = st.button(tr("Run comparison"), type="primary", disabled=not keys, width="stretch")
        with options, st.popover(tr("Settings"), icon=":material/tune:", width="stretch"):
            st.markdown(tr("**Simulated Annealing**"))
            annealing = annealing_controls("comparison")
            st.markdown(tr("**Genetic Algorithm**"))
            genetic = genetic_controls(problem, "comparison")
            settings = (annealing, genetic)
            st.caption(tr("Dynamic Programming uses capacity states. The heuristic evaluation budget does not apply."))
        if pressed:
            try:
                if "annealing" in keys:
                    validate_settings(annealing)
            except ValueError as exc:
                st.error(error_text(exc))
            else:
                with st.spinner(tr("Running available methods…")):
                    runs, issues = run_comparison(problem, budget, seed, annealing, keys, genetic)
                st.session_state.comparison_run = (budget, seed, runs, issues, settings)

    saved = st.session_state.comparison_run
    if not saved:
        st.subheader(tr("What will you compare?"))
        st.markdown('<div class="method-list">' + "".join(
            f'<article style="--ink:{SOLVERS[key].color}"><b>{tr(SOLVERS[key].label)}</b>'
            f'<p>{tr(SOLVERS[key].description)}</p></article>' for key in keys
        ) + '</div>', unsafe_allow_html=True)
        st.caption(tr("Each curve will stop at the actual evaluation count. The CSV includes all validated runs."))
        return
    saved_budget, saved_seed, runs, issues, saved_settings = saved
    if (saved_budget, saved_seed, saved_settings) != (budget, seed, settings):
        st.info(tr("Settings have changed. Charts and export still show the completed comparison."))
    notes = [tr("Live run · budget {:,} · seed {}", saved_budget, saved_seed)]
    for key, issue in issues.items():
        st.warning(f"{tr(SOLVERS[key].label)} · {error_text(issue)}")
    if not runs:
        st.info(tr("This attempt produced no validated results."))
        return
    for key, run in runs.items():
        if run.budget is not None and run.result.evaluations < run.budget:
            notes.append(tr("{} stopped after {:,} of {:,} evaluations.", tr(SOLVERS[key].label), run.result.evaluations, run.budget))
    optimum, reference = exact_reference(problem, runs)
    series = [(SOLVERS[key].label, run, SOLVERS[key].color)
              for key, run in runs.items() if key != "dp"]
    if len(series) == 1:
        st.caption(tr("One heuristic is available. A ranking requires multiple heuristics."))
    if optimum is not None and any(run.result.total_value > optimum for run in runs.values()):
        st.warning(tr("A heuristic exceeded the exact reference. Check the solver implementations before interpreting gaps."))
    rows = comparison_rows(problem, runs)
    if series:
        if optimum is not None:
            st.subheader(tr("Convergence · {} optimum {:,}", tr(reference), optimum))
        else:
            st.subheader("Convergence")
        st.caption("  ·  ".join(notes))
        plot(convergence(series, optimum, reference), "comparison_convergence")
    lines = []
    for key, row in zip(runs, rows):
        solver = SOLVERS[key]
        gap = row["Gap (%)"]
        gap_text = "Exact" if solver.exact else ("—" if gap is None else number(gap, ".2f") + tr("%"))
        used = "—" if solver.exact else number(row["Evaluations"], ",")
        lines.append(f'<tr><td style="color:{solver.color}"><b>{tr(solver.label)}</b></td>'
                     f'<td>{number(row["Value"], ",")}</td><td>{gap_text}</td><td>{used}</td>'
                     f'<td>{number(row["Utilization (%)"], ".1f")}{tr("%")}</td><td>{number(row["Time (ms)"], ".3f")}</td></tr>')
    headers = ("Method", "Value", "Gap", "Evaluations", "Load", "Time (ms)")
    head = "".join(f"<th>{tr(label)}</th>" for label in headers)
    st.markdown(f'<div style="overflow:auto"><table class="lab-table"><tr>{head}</tr>'
                + "".join(lines) + '</table></div>', unsafe_allow_html=True)
    if "dp" in runs:
        st.caption(tr("DP uses table states. Its timing is separate from the heuristic budget comparison."))
    heuristics = {key: run for key, run in runs.items() if not SOLVERS[key].exact}
    if len(heuristics) > 1:
        left, right = st.columns(2)
        with left:
            st.subheader(tr("Solution quality"))
            plot(comparison_bars(heuristics), "comparison_quality")
        with right:
            st.subheader(tr("Runtime"))
            plot(comparison_bars(heuristics, runtime=True), "comparison_runtime")
    with st.expander(tr("Run measurements")):
        displayed = pd.DataFrame(rows).rename(columns={"Items": "Problem items", "Infeasible": "Infeasible evaluations"})
        displayed.insert(displayed.columns.get_loc("Problem items") + 1, "Selected items",
                         [sum(run.result.solution) for run in runs.values()])
        for column in ("Algorithm", "Method", "Exact reference"):
            displayed[column] = displayed[column].map(tr)
        display_table(displayed, hide_index=True, width="stretch", column_config={
            "Time (ms)": st.column_config.NumberColumn(tr("Time (ms)"), format="%.2f"),
            "Gap (%)": st.column_config.NumberColumn(tr("Gap (%)"), format="%.2f"),
            "Utilization (%)": st.column_config.NumberColumn(tr("Capacity used (%)"), format="%.1f"),
        })
    st.download_button(tr("Download comparison CSV"), comparison_csv(rows),
                       file_name="knapsack-comparison.csv", mime="text/csv")
