"""Solver execution, recorded replay and annealing theory tools."""

import streamlit as st

from lab.i18n import dimensions, error_text, french, number, tr

from lab.charts import (
    OUTCOMES, acceptance_curve, convergence, decisions, temperatures, trace_values,
)
from lab.domain import (
    DP_CELL_LIMIT, MAX_BUDGET, MAX_TRACE, SOLVERS, exact_cells, execute, probability,
)
from lab.state import DEFAULT_ANNEALING, genetic_controls, annealing_controls, remember, run_inputs
from lab.ui import display_table, heading, item_rows, packing_panel, plot, probability_scale, readout

EXPLANATIONS = {
    "accepted_improving": "The candidate fit and increased the current objective. Improvements are accepted.",
    "accepted_equal": "The candidate fit and kept the same objective. Ties are accepted.",
    "accepted_worsening": "The candidate lowered the objective. The recorded draw was below the acceptance probability.",
    "rejected_worsening": "The candidate lowered the objective. The recorded draw was at or above the acceptance probability.",
    "infeasible": "The candidate exceeded capacity and was rejected before value scoring or an acceptance draw.",
}


def explorer(problem, statuses):
    heading(tr("Algorithm Explorer"), tr("Run a solver and inspect how the search moves through feasible and infeasible packings."))
    search, simulator, playground = st.tabs([tr("Run & replay"), tr("Temperature simulator"), tr("Parameter playground")])
    with search:
        explorer_run(problem, statuses)
    with simulator:
        temperature_simulator()
    with playground:
        parameter_playground(problem, statuses)


def explorer_run(problem, statuses):
    ready = [key for key, status in statuses.items() if status == "Available"]
    if not ready:
        st.info(tr("No solver passed the availability check."))
        return
    preferred = st.session_state.preferences.get("solver")
    if preferred not in ready:
        st.session_state.preferences["solver"] = ready[0]
    controls, output = st.columns([0.9, 2.1], gap="medium")
    with controls, st.container(key="console"):
        st.subheader(tr("Run configuration"))
        key = remember(st.selectbox, tr("Algorithm"), "solver", ready[0], options=ready,
                       format_func={k: tr(SOLVERS[k].label) for k in ready}.get)
        solver = SOLVERS[key]
        st.markdown(f'<div class="method-title" style="--ink:{solver.color}">{tr(solver.label)}</div>'
                    f'<p class="lab-note">{tr(solver.description)}</p>', unsafe_allow_html=True)
        trace = key == "annealing"
        settings = {}
        if trace:
            with st.expander(tr("Annealing parameters")):
                settings = annealing_controls("run")
        elif key == "genetic":
            with st.expander(tr("Genetic parameters")):
                settings = genetic_controls(problem, "explorer")
        budget = seed = None
        blocked = key == "dp" and exact_cells(problem) > DP_CELL_LIMIT
        if SOLVERS[key].exact:
            st.caption(tr("The exact reference uses no heuristic evaluation budget."))
        else:
            budget, seed = run_inputs("explorer", MAX_TRACE)
        if blocked:
            st.warning(tr("This instance exceeds the {:,}-cell exact reference limit.", DP_CELL_LIMIT))
        if trace:
            st.caption(tr("Replay records one event per evaluation, up to {:,} per run.", MAX_TRACE))
        if st.button(tr("Run solver"), type="primary", disabled=blocked, width="stretch"):
            try:
                with st.spinner(tr("Running {}…", tr(SOLVERS[key].label))):
                    run = execute(key, problem, budget, seed, settings, trace=trace)
            except NotImplementedError:
                st.warning(tr("This solver implementation is pending."))
            except Exception as exc:
                st.error(f"{tr('Could not complete the run')} · {error_text(exc)}")
            else:
                st.session_state.explorer_run = (key, run)
                st.session_state.replay_step = 0

    saved = st.session_state.explorer_run
    with output:
        if not saved:
            st.subheader(tr("Decision Inspector") if trace else tr("Search workspace"))
            st.info(tr("Run a solver to see its packing. Select Simulated Annealing for decision replay."))
            st.caption(dimensions(problem))
            display_table(item_rows(problem), hide_index=True, height=min(255, 40 + 35 * problem.item_count))
            return
        saved_key, run = saved
        if (saved_key, run.budget, run.seed, run.settings) != (key, budget, seed, settings):
            st.info(tr("Settings have changed. The results below still reflect the completed run."))
        summary = tr("{} · best value {:,}", tr(SOLVERS[saved_key].label), run.result.total_value)
        if run.budget is not None:
            summary += " · " + tr("{:,} / {:,} evaluations · seed {}", run.result.evaluations, run.budget, run.seed)
        st.caption(summary)
        if saved_key == "annealing" and run.steps:
            replay(problem, run)
        elif saved_key == "annealing":
            st.info(tr("This run evaluated no proposals. Replay starts after the first evaluation."))
        elif saved_key != "dp":
            solver = SOLVERS[saved_key]
            st.subheader(tr("Best feasible value"))
            plot(convergence([(solver.label, run, solver.color)]), "solver_convergence")
        else:
            st.subheader(tr("Exact packing"))
            show_result(problem, saved_key, run)
            return
    with st.expander(tr("Best feasible packing and run measurements"), expanded=not run.steps):
        show_result(problem, saved_key, run)
        if saved_key == "genetic":
            st.caption(" | ".join(f"{tr(k.replace('_', ' ').capitalize())} {number(v, 'g')}" for k, v in run.settings.items()))
        elif run.settings:
            st.caption(tr("{} cooling · rate {:g} · initial {:g} · stop {:g}",
                          tr(run.settings["cooling_schedule"].capitalize()), run.settings["cooling_rate"],
                          run.settings["initial_temperature"], run.settings["stopping_temperature"]))
    if not SOLVERS[saved_key].exact:
        with st.expander(tr("Improvement history")):
            display_table([{"Evaluation": count, "Best feasible value": value}
                          for count, value in run.result.best_value_history],
                         hide_index=True, width="stretch")


def show_result(problem, key, run):
    result = run.result
    stats = [("Solver time", f"{result.elapsed_seconds * 1000:.3f} ms")]
    if not SOLVERS[key].exact:
        stats.extend([("Evaluations", f"{result.evaluations:,}"),
                      ("Infeasible candidates", f"{result.infeasible_evaluations:,}")])
    if run.steps:
        stats.append(("Final current value", f"{run.steps[-1].current_value:,}"))
    readout([(label, value, "") for label, value in stats])
    st.markdown(tr("**Best feasible packing**"))
    packing_panel(problem, result.solution, result.total_weight, result.total_value)
    with st.expander(tr("Selected and unselected items"), expanded=True):
        display_table(item_rows(problem, result.solution), hide_index=True, width="stretch",
                     height=min(260, 40 + 35 * problem.item_count))


def move_replay(target):
    st.session_state.replay_step = target


def replay(problem, run):
    st.subheader(tr("Decision Inspector"))
    steps = run.steps
    if len(steps) != run.result.evaluations:
        st.error(tr("The recorded trace is incomplete."))
        return
    timeline, actions = st.columns([1, 1.75] if french() else [1, 1.45], gap="small", vertical_alignment="center")
    with timeline:
        selected = st.slider(tr("Evaluation timeline"), min_value=0, max_value=len(steps), step=1, key="replay_step")
    with actions:
        start, previous, following = st.columns(3, gap="small")
        start.button(tr("Reset replay"), on_click=move_replay, args=(0,), disabled=selected == 0, width="stretch")
        previous.button(tr("Previous step"), on_click=move_replay, args=(max(0, selected - 1),),
                        disabled=selected == 0, width="stretch")
        following.button(tr("Next step"), on_click=move_replay, args=(min(len(steps), selected + 1),),
                         disabled=selected == len(steps), width="stretch")
    if not selected:
        with st.container(border=True):
            st.markdown(tr("**Evaluation 0 · Initial state**"))
            st.write(tr("The run starts with an empty knapsack. Current and best value are both zero."))
    else:
        step = steps[selected - 1]
        label, color, _ = OUTCOMES[step.outcome]
        label = tr(label)
        proposal = tr(step.move_type.capitalize() if step.move_type else "Unavailable")
        feasible = tr("Infeasible" if step.outcome == "infeasible" else "Feasible")
        delta = "—" if step.delta is None else number(step.delta, "+,")
        candidate = number(step.candidate_value, ",") if step.candidate_value is not None else "—"
        st.markdown(
            f'<div class="instrument" style="--ink:{color}"><div class="verdict">'
            f'<strong>{label} · Δ {delta}</strong><span>{proposal} · T {number(step.temperature, ".5g")}</span></div>'
            f'<div class="pathway"><div><small>{tr("Previous")}</small><b>{number(step.previous_value, ",")}</b></div>'
            f'<div><small>{tr("Candidate")}</small><b style="color:{color}">{candidate}</b></div>'
            f'<div class="lab-current"><small>{tr("Current")}</small><b>{number(step.current_value, ",")}</b></div>'
            f'<div class="lab-best"><small>{tr("Best kept")}</small><b>{number(step.best_value, ",")}</b></div></div>'
            f'<div class="lab-note">{tr("Evaluation")} {number(selected, ",")} · {tr("weight")} {number(step.candidate_weight, ",")} / {number(problem.capacity, ",")}</div>'
            f'<div>{tr(EXPLANATIONS[step.outcome])}</div></div>', unsafe_allow_html=True)
        if step.random_draw is not None and step.acceptance_probability is not None:
            probability_scale(step.acceptance_probability, step.random_draw)
        with st.expander(tr("Raw trace for this evaluation")):
            fields = {
                "Evaluation": step.evaluation, "Move": proposal, "Outcome": label,
                "Feasibility": feasible, "Candidate weight": step.candidate_weight,
                "Previous value": step.previous_value, "Candidate value": step.candidate_value,
                "Value change": step.delta, "Temperature": step.temperature,
                "Acceptance probability": step.acceptance_probability, "Random draw": step.random_draw,
                "Current value": step.current_value, "Best value": step.best_value,
            }
            display_table([{"Recorded field": tr(name), "Value": number(str(value)) if value is not None else "—"}
                          for name, value in fields.items()], hide_index=True, width="stretch")
    plot(trace_values(steps, selected), "replay_values")
    with st.expander(tr("Temperature and decision traces")):
        plot(temperatures(steps, selected), "replay_temperature")
        plot(decisions(steps, selected), "replay_outcomes")


def temperature_simulator():
    controls, curve = st.columns([1, 1.65], gap="medium")
    with controls:
        st.subheader(tr("Worsening-move acceptance"))
        st.caption(tr("Theoretical model · no recorded solver data"))
        st.latex(tr(r"P(\mathrm{accept}) = e^{-L/T}"))
        temperature = remember(st.number_input, tr("Test temperature"), "theory_temperature", 10.0,
                               min_value=0.000001, max_value=1e6, step=1.0, format="%.6g",
                               help=tr("Positive temperature from 0.000001 to 1,000,000. Try 1, 10 and 100."))
        loss = remember(st.number_input, tr("Objective value loss"), "theory_loss", 5.0,
                        min_value=0.0, max_value=1e6, step=1.0,
                        help=tr("A nonnegative loss in objective units, from 0 to 1,000,000."))
        chance = probability(temperature, loss)
        readout([("Acceptance probability", f"{chance:.2%}", "lab-best")])
        probability_scale(chance)
    with curve:
        plot(acceptance_curve(temperature, loss), "theoretical_probability")
        st.caption(tr("Higher temperatures make temporary losses easier to accept and encourage exploration. "
                   "As temperature falls, the search favors improving and equal moves."))


def parameter_playground(problem, statuses):
    st.subheader(tr("Compare two annealing configurations"))
    st.caption(tr("Both runs use the active problem, the same seed, and the same maximum number of evaluations."))
    budget, seed = run_inputs("playground", MAX_BUDGET)
    with st.expander(tr("Edit configurations A and B")):
        left, right = st.columns(2)
        with left:
            st.markdown("**Configuration A**")
            settings_a = annealing_controls("play_a")
        with right:
            st.markdown("**Configuration B**")
            settings_b = annealing_controls("play_b", {**DEFAULT_ANNEALING, "initial_temperature": 0.1})
    settings = (settings_a, settings_b)
    if st.button(tr("Run A/B experiment"), type="primary", disabled=statuses["annealing"] != "Available"):
        try:
            with st.spinner(tr("Running both configurations…")):
                runs = tuple(execute("annealing", problem, budget, seed, option) for option in settings)
        except NotImplementedError:
            st.warning(tr("Simulated Annealing is pending."))
        except Exception as exc:
            st.error(f"{tr('Could not complete the experiment')} · {error_text(exc)}")
        else:
            st.session_state.playground_run = budget, seed, settings, runs
    saved = st.session_state.playground_run
    if not saved:
        st.info(tr("Run the pair to compare their best feasible value over time."))
        return
    saved_budget, saved_seed, saved_settings, runs = saved
    if (saved_budget, saved_seed, saved_settings) != (budget, seed, settings):
        st.info(tr("Settings have changed. The charts still show the completed pair."))
    st.caption(tr("Completed pair · budget {:,} · seed {}", saved_budget, saved_seed))
    plot(convergence([("Configuration A", runs[0], "#2DD4BF"), ("Configuration B", runs[1], "#9debe4")]),
         "playground_convergence")
    for col, tag, run in zip(st.columns(2), ("A", "B"), runs):
        with col:
            st.markdown(f"**Configuration {tag}**")
            readout([("Best value", run.result.total_value, "lab-best"),
                     ("Used budget", f"{run.result.evaluations:,} / {run.budget:,}", ""),
                     ("Infeasible", run.result.infeasible_evaluations, "")])
    difference = runs[1].result.total_value - runs[0].result.total_value
    st.caption(tr("B − A best value · {:+,} on this instance and seed.", difference))
    display_table([
        {"Configuration": label, "Best value": run.result.total_value, "Evaluations": run.result.evaluations,
         "Infeasible": run.result.infeasible_evaluations, "Initial temperature": run.settings["initial_temperature"],
         "Cooling schedule": tr(run.settings["cooling_schedule"]), "Cooling rate": run.settings["cooling_rate"],
         "Stop temperature": run.settings["stopping_temperature"]}
        for label, run in zip(("A", "B"), runs)
    ], hide_index=True, width="stretch")
