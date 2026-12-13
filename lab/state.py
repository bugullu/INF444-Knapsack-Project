"""Session state that survives page changes and invalidates results by problem."""

import streamlit as st

from data.example import EXAMPLE_PROBLEM

DEFAULT_ANNEALING = {
    "initial_temperature": 10.0,
    "cooling_rate": 0.99,
    "cooling_schedule": "geometric",
    "stopping_temperature": 0.01,
}
RUN_KEYS = ("explorer_run", "comparison_run", "playground_run")


def initialize(state):
    state.setdefault("problem", EXAMPLE_PROBLEM)
    state.setdefault("problem_label", "Classroom example")
    state.setdefault("problem_revision", 0)
    state.setdefault("selected_items", [])
    state.setdefault("preferences", {})
    state.setdefault("replay_step", 0)
    for key in RUN_KEYS:
        state.setdefault(key, None)


def set_problem(state, problem, label, *, replace_inputs=False):
    if problem != state["problem"]:
        for key in RUN_KEYS:
            state[key] = None
        state["selected_items"] = []
        state["replay_step"] = 0
        state["problem_revision"] += 1
        state["problem"] = problem
    elif replace_inputs:
        state["problem_revision"] += 1
    state["problem_label"] = label


def remember(widget, label, name, default, **kwargs):
    """Separate Streamlit's temporary widget keys from durable preferences."""
    state = st.session_state
    preferences = state["preferences"]
    kwargs["key"] = f"input_{name}"
    value = preferences.get(name, default)
    if widget in (st.selectbox, st.radio):
        kwargs["index"] = kwargs["options"].index(value)
    else:
        kwargs["value"] = value
    value = widget(label, **kwargs)
    preferences[name] = value
    return value


def annealing_controls(prefix, defaults=None):
    defaults = defaults or DEFAULT_ANNEALING
    left, right = st.columns(2)
    with left:
        initial = remember(st.number_input, "Initial temperature", prefix + "_initial",
                           defaults["initial_temperature"], min_value=0.000001, max_value=1e9,
                           step=1.0, format="%.6g",
                           help="Higher starting temperatures make feasible losses easier to accept.")
        rate = remember(st.number_input, "Cooling rate", prefix + "_rate", defaults["cooling_rate"],
                        min_value=0.000001, max_value=0.999999, step=0.001, format="%.6f",
                        help="Geometric cooling multiplies by this rate after each evaluation. Linear cooling uses an absolute decrement.")
    with right:
        schedule = remember(st.selectbox, "Cooling schedule", prefix + "_schedule", defaults["cooling_schedule"],
                            options=["geometric", "linear"], format_func=str.capitalize)
        stopping = remember(st.number_input, "Stopping temperature", prefix + "_stop",
                            defaults["stopping_temperature"], min_value=0.000001, max_value=1e9,
                            step=0.01, format="%.6g",
                            help="The solver stops before evaluating at or below this temperature.")
    return dict(initial_temperature=initial, cooling_rate=rate,
                cooling_schedule=schedule, stopping_temperature=stopping)


def run_inputs(prefix, limit, default=300):
    left, right = st.columns(2)
    with left:
        budget = remember(st.number_input, "Evaluation budget", prefix + "_budget", default,
                          min_value=0, max_value=limit, step=1,
                          help="Maximum candidate proposals, including overweight ones.")
    with right:
        seed = remember(st.number_input, "Solver seed", prefix + "_seed", 42,
                        min_value=0, max_value=2_147_483_647, step=1,
                        help="Use the same seed and settings to replay the same search.")
    return budget, seed


def genetic_controls(problem):
    population = st.number_input("Population size", 2, 500, 40)
    crossover = st.number_input("Crossover rate", 0.0, 1.0, 0.8, step=0.05)
    mutation = st.number_input("Mutation rate", 0.0, 1.0, 1 / problem.item_count,
                               step=0.001, format="%.6f", help="Probability per gene.")
    tournament = st.number_input("Tournament size", 1, population, min(3, population))
    elites = st.number_input("Elitism", 0, population - 1, 1)
    return dict(population_size=population, crossover_rate=crossover,
                mutation_rate=mutation, tournament_size=tournament, elitism=elites)
