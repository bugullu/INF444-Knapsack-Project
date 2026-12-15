"""Solver execution, recorded replay and annealing theory tools."""

import streamlit as st

from lab.charts import (
    OUTCOMES, acceptance_curve, convergence, decisions, temperatures, trace_values,
)
from lab.domain import (
    DP_CELL_LIMIT, MAX_BUDGET, MAX_TRACE, SOLVERS, exact_cells, execute, probability,
)
from lab.state import DEFAULT_ANNEALING, genetic_controls, annealing_controls, remember, run_inputs
from lab.ui import heading, item_rows, packing_panel, plot, probability_scale, readout

EXPLANATIONS = {
    "accepted_improving": "The candidate fit and increased the current objective. Improvements are accepted.",
    "accepted_equal": "The candidate fit and kept the same objective. Ties are accepted.",
    "accepted_worsening": "The candidate lowered the objective. The recorded draw was below the acceptance probability.",
    "rejected_worsening": "The candidate lowered the objective. The recorded draw was at or above the acceptance probability.",
    "infeasible": "The candidate exceeded capacity and was rejected before value scoring or an acceptance draw.",
}


def explorer(problem, statuses):
    heading("Algorithm Explorer", "Run a solver and inspect how the search moves through feasible and infeasible packings.")
    search, simulator, playground = st.tabs(["Run & replay", "Temperature simulator", "Parameter playground"])
    with search:
        explorer_run(problem, statuses)
    with simulator:
        temperature_simulator()
    with playground:
        parameter_playground(problem, statuses)


def explorer_run(problem, statuses):
    ready = [key for key, status in statuses.items() if status == "Available"]
    if not ready:
        st.info("No solver passed the availability check.")
        return
    preferred = st.session_state.preferences.get("solver")
    if preferred not in ready:
        st.session_state.preferences["solver"] = ready[0]
    controls, output = st.columns([0.9, 2.1], gap="medium")
    with controls, st.container(key="console"):
        st.subheader("Run configuration")
        key = remember(st.selectbox, "Algorithm", "solver", ready[0], options=ready,
                       format_func=lambda name: SOLVERS[name].label)
        solver = SOLVERS[key]
        st.markdown(f'<div class="method-title" style="--ink:{solver.color}">{solver.label}</div>'
                    f'<p class="lab-note">{solver.description}</p>', unsafe_allow_html=True)
        trace = key == "annealing"
        settings = {}
        if trace:
            with st.expander("Annealing parameters"):
                settings = annealing_controls("run")
        elif key == "genetic":
            with st.expander("Genetic parameters"):
                settings = genetic_controls(problem)
        budget = seed = None
        blocked = key == "dp" and exact_cells(problem) > DP_CELL_LIMIT
        if SOLVERS[key].exact:
            st.caption("The exact reference uses no heuristic evaluation budget.")
        else:
            budget, seed = run_inputs("explorer", MAX_TRACE)
        if blocked:
            st.warning(f"This instance exceeds the {DP_CELL_LIMIT:,}-cell exact reference limit.")
        if trace:
            st.caption(f"Replay records one event per evaluation, up to {MAX_TRACE:,} per run.")
        if st.button("Run solver", type="primary", disabled=blocked, width="stretch"):
            try:
                with st.spinner(f"Running {SOLVERS[key].label}…"):
                    run = execute(key, problem, budget, seed, settings, trace=trace)
            except NotImplementedError:
                st.warning("This solver implementation is pending.")
            except Exception as exc:
                st.error(f"Could not complete the run · {type(exc).__name__}: {exc}")
            else:
                st.session_state.explorer_run = (key, run)
                st.session_state.replay_step = 0

    saved = st.session_state.explorer_run
    with output:
        if not saved:
            st.subheader("Decision Inspector" if trace else "Search workspace")
            st.info("Run a solver to see its packing. Select Simulated Annealing for decision replay.")
            st.caption(f"{problem.item_count} items · capacity {problem.capacity:,}")
            st.dataframe(item_rows(problem), hide_index=True, height=min(255, 40 + 35 * problem.item_count))
            return
        saved_key, run = saved
        if (saved_key, run.budget, run.seed, run.settings) != (key, budget, seed, settings):
            st.info("Settings have changed. The results below still reflect the completed run.")
        summary = f"{SOLVERS[saved_key].label} · best value {run.result.total_value:,}"
        if run.budget is not None:
            summary += f" · {run.result.evaluations:,} / {run.budget:,} evaluations · seed {run.seed}"
        st.caption(summary)
        if saved_key == "annealing" and run.steps:
            replay(problem, run)
        elif saved_key == "annealing":
            st.info("This run evaluated no proposals. Replay starts after the first evaluation.")
        elif saved_key != "dp":
            solver = SOLVERS[saved_key]
            st.subheader("Best feasible value")
            plot(convergence([(solver.label, run, solver.color)]), "solver_convergence")
        else:
            st.subheader("Exact packing")
            show_result(problem, saved_key, run)
            return
    with st.expander("Best feasible packing and run measurements", expanded=not run.steps):
        show_result(problem, saved_key, run)
        if saved_key == "genetic":
            st.caption(" | ".join(f"{k.replace('_', ' ').capitalize()} {v:g}" for k, v in run.settings.items()))
        elif run.settings:
            st.caption(f"{run.settings['cooling_schedule'].capitalize()} cooling · rate {run.settings['cooling_rate']:g} "
                       f"· initial {run.settings['initial_temperature']:g} · stop {run.settings['stopping_temperature']:g}")
    if not SOLVERS[saved_key].exact:
        with st.expander("Improvement history"):
            st.dataframe([{"Evaluation": count, "Best feasible value": value}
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
    st.markdown("**Best feasible packing**")
    packing_panel(problem, result.solution, result.total_weight, result.total_value)
    with st.expander("Selected and unselected items", expanded=True):
        st.dataframe(item_rows(problem, result.solution), hide_index=True, width="stretch",
                     height=min(260, 40 + 35 * problem.item_count))


def move_replay(target):
    st.session_state.replay_step = target


def replay(problem, run):
    st.subheader("Decision Inspector")
    steps = run.steps
    if len(steps) != run.result.evaluations:
        st.error("The recorded trace is incomplete.")
        return
    timeline, actions = st.columns([1, 1.45], gap="small", vertical_alignment="center")
    with timeline:
        selected = st.slider("Evaluation timeline", min_value=0, max_value=len(steps), step=1, key="replay_step")
    with actions:
        start, previous, following = st.columns(3, gap="small")
        start.button("Reset replay", on_click=move_replay, args=(0,), disabled=selected == 0, width="stretch")
        previous.button("Previous step", on_click=move_replay, args=(max(0, selected - 1),),
                        disabled=selected == 0, width="stretch")
        following.button("Next step", on_click=move_replay, args=(min(len(steps), selected + 1),),
                         disabled=selected == len(steps), width="stretch")
    if not selected:
        with st.container(border=True):
            st.markdown("**Evaluation 0 · Initial state**")
            st.write("The run starts with an empty knapsack. Current and best value are both zero.")
    else:
        step = steps[selected - 1]
        label, color, _ = OUTCOMES[step.outcome]
        proposal = step.move_type.capitalize() if step.move_type else "Unavailable"
        feasible = "Infeasible" if step.outcome == "infeasible" else "Feasible"
        delta = "—" if step.delta is None else f"{step.delta:+d}"
        candidate = step.candidate_value if step.candidate_value is not None else "—"
        st.markdown(
            f'<div class="instrument" style="--ink:{color}"><div class="verdict">'
            f'<strong>{label} · Δ {delta}</strong><span>{proposal} · T {step.temperature:.5g}</span></div>'
            f'<div class="pathway"><div><small>Previous</small><b>{step.previous_value:,}</b></div>'
            f'<div><small>Candidate</small><b style="color:{color}">{candidate}</b></div>'
            f'<div class="lab-current"><small>Current</small><b>{step.current_value:,}</b></div>'
            f'<div class="lab-best"><small>Best kept</small><b>{step.best_value:,}</b></div></div>'
            f'<div class="lab-note">Evaluation {selected:,} · weight {step.candidate_weight:,} / {problem.capacity:,}</div>'
            f'<div>{EXPLANATIONS[step.outcome]}</div></div>', unsafe_allow_html=True)
        if step.random_draw is not None and step.acceptance_probability is not None:
            probability_scale(step.acceptance_probability, step.random_draw)
        with st.expander("Raw trace for this evaluation"):
            fields = {
                "Evaluation": step.evaluation, "Move": proposal, "Outcome": label,
                "Feasibility": feasible, "Candidate weight": step.candidate_weight,
                "Previous value": step.previous_value, "Candidate value": step.candidate_value,
                "Value change": step.delta, "Temperature": step.temperature,
                "Acceptance probability": step.acceptance_probability, "Random draw": step.random_draw,
                "Current value": step.current_value, "Best value": step.best_value,
            }
            st.dataframe([{"Recorded field": name, "Value": str(value) if value is not None else "—"}
                          for name, value in fields.items()], hide_index=True, width="stretch")
    plot(trace_values(steps, selected), "replay_values")
    with st.expander("Temperature and decision traces"):
        plot(temperatures(steps, selected), "replay_temperature")
        plot(decisions(steps, selected), "replay_outcomes")


def temperature_simulator():
    controls, curve = st.columns([1, 1.65], gap="medium")
    with controls:
        st.subheader("Worsening-move acceptance")
        st.caption("Theoretical model · no recorded solver data")
        st.latex(r"P(\mathrm{accept}) = e^{-L/T}")
        temperature = remember(st.number_input, "Test temperature", "theory_temperature", 10.0,
                               min_value=0.000001, max_value=1e6, step=1.0, format="%.6g",
                               help="Positive temperature from 0.000001 to 1,000,000. Try 1, 10 and 100.")
        loss = remember(st.number_input, "Objective value loss", "theory_loss", 5.0,
                        min_value=0.0, max_value=1e6, step=1.0,
                        help="A nonnegative loss in objective units, from 0 to 1,000,000.")
        chance = probability(temperature, loss)
        readout([("Acceptance probability", f"{chance:.2%}", "lab-best")])
        probability_scale(chance)
    with curve:
        plot(acceptance_curve(temperature, loss), "theoretical_probability")
        st.caption("Higher temperatures make temporary losses easier to accept and encourage exploration. "
                   "As temperature falls, the search favors improving and equal moves.")


def parameter_playground(problem, statuses):
    st.subheader("Compare two annealing configurations")
    st.caption("Both runs use the active problem, the same seed, and the same maximum number of evaluations.")
    budget, seed = run_inputs("playground", MAX_BUDGET)
    with st.expander("Edit configurations A and B"):
        left, right = st.columns(2)
        with left:
            st.markdown("**Configuration A**")
            settings_a = annealing_controls("play_a")
        with right:
            st.markdown("**Configuration B**")
            settings_b = annealing_controls("play_b", {**DEFAULT_ANNEALING, "initial_temperature": 0.1})
    settings = (settings_a, settings_b)
    if st.button("Run A/B experiment", type="primary", disabled=statuses["annealing"] != "Available"):
        try:
            with st.spinner("Running both configurations…"):
                runs = tuple(execute("annealing", problem, budget, seed, option) for option in settings)
        except NotImplementedError:
            st.warning("Simulated Annealing is pending.")
        except Exception as exc:
            st.error(f"Could not complete the experiment · {type(exc).__name__}: {exc}")
        else:
            st.session_state.playground_run = budget, seed, settings, runs
    saved = st.session_state.playground_run
    if not saved:
        st.info("Run the pair to compare their best feasible value over time.")
        return
    saved_budget, saved_seed, saved_settings, runs = saved
    if (saved_budget, saved_seed, saved_settings) != (budget, seed, settings):
        st.info("Settings have changed. The charts still show the completed pair.")
    st.caption(f"Completed pair · budget {saved_budget:,} · seed {saved_seed}")
    plot(convergence([("Configuration A", runs[0], "#2DD4BF"), ("Configuration B", runs[1], "#9debe4")]),
         "playground_convergence")
    for col, tag, run in zip(st.columns(2), ("A", "B"), runs):
        with col:
            st.markdown(f"**Configuration {tag}**")
            readout([("Best value", run.result.total_value, "lab-best"),
                     ("Used budget", f"{run.result.evaluations:,} / {run.budget:,}", ""),
                     ("Infeasible", run.result.infeasible_evaluations, "")])
    difference = runs[1].result.total_value - runs[0].result.total_value
    st.caption(f"B − A best value · {difference:+,} on this instance and seed.")
    st.dataframe([
        {"Configuration": label, "Best value": run.result.total_value, "Evaluations": run.result.evaluations,
         "Infeasible": run.result.infeasible_evaluations, "Initial temperature": run.settings["initial_temperature"],
         "Cooling schedule": run.settings["cooling_schedule"], "Cooling rate": run.settings["cooling_rate"],
         "Stop temperature": run.settings["stopping_temperature"]}
        for label, run in zip(("A", "B"), runs)
    ], hide_index=True, width="stretch")
