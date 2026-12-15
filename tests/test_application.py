import csv
import io
from dataclasses import replace
from itertools import product
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from core.models import AlgorithmResult, KnapsackProblem
from data.example import EXAMPLE_PROBLEM
from lab.charts import convergence, decisions, trace_values
from lab.domain import (
    MAX_TRACE, SOLVERS, comparison_csv, comparison_rows, convergence_points,
    create_problem, exact_cells, execute, generate_problem, manual_solution,
    optimality_gap, probability, run_comparison, scenarios,
)
from lab.state import DEFAULT_ANNEALING, initialize, set_problem


def test_create_problem_normalizes_editor_numbers():
    problem = create_problem([{"Weight": 2.0, "Value": 3}], 2)
    assert problem == KnapsackProblem((2,), (3,), 2)


@pytest.mark.parametrize("rows, capacity", [
    ([], 1), ([{"Weight": 2.5, "Value": 3}], 1), ([{"Weight": 2, "Value": None}], 1),
    ([{"Weight": True, "Value": 3}], 1), ([{"Weight": 2, "Value": 3}], 0),
    ([{"Weight": 1, "Value": 1}] * 251, 100),
])
def test_invalid_problem(rows, capacity):
    with pytest.raises(ValueError):
        create_problem(rows, capacity)


def test_seeded_problems_and_hand_checkable_scenarios():
    assert generate_problem(20, 12) == generate_problem(20, 12)
    assert generate_problem(20, 12) != generate_problem(20, 13)
    presets = scenarios()
    assert presets == scenarios()
    tight = presets["Tight capacity"][0]
    relaxed = presets["Relaxed capacity"][0]
    assert (tight.weights, tight.values) == (relaxed.weights, relaxed.values)
    assert relaxed.capacity == sum(relaxed.weights)

    for name, expected in [("Classroom example", 8), ("Hand-checkable optimum", 11),
                           ("Single-move local optimum", 15)]:
        problem = presets[name][0]
        feasible_values = [
            manual_solution(problem, [i for i, bit in enumerate(bits) if bit])[2]
            for bits in product((0, 1), repeat=problem.item_count)
            if sum(bit * w for bit, w in zip(bits, problem.weights)) <= problem.capacity
        ]
        assert max(feasible_values) == expected


def test_manual_overweight_selection():
    assert manual_solution(EXAMPLE_PROBLEM, [0, 2]) == ((1, 0, 1), 6, 9)
    with pytest.raises(ValueError):
        manual_solution(EXAMPLE_PROBLEM, [3])


def test_actual_trace_records_acceptance_inputs_and_charts():
    run = execute("annealing", EXAMPLE_PROBLEM, 100, 42, DEFAULT_ANNEALING, trace=True)
    assert run.result.total_value == 8
    assert len(run.steps) == run.result.evaluations
    assert {step.move_type for step in run.steps} == {"flip", "swap"}
    for step in run.steps:
        if step.outcome == "infeasible":
            assert step.candidate_value is step.delta is step.acceptance_probability is step.random_draw is None
            continue
        assert step.delta == step.candidate_value - step.previous_value
        if step.delta < 0:
            assert step.acceptance_probability == pytest.approx(probability(step.temperature, -step.delta))
            assert (step.random_draw < step.acceptance_probability) == (step.outcome == "accepted_worsening")
        else:
            assert step.random_draw is None and step.acceptance_probability == 1
    fig = trace_values(run.steps, 3)
    assert list(fig.data[0].x) == list(range(run.result.evaluations + 1))
    assert fig.layout.shapes[0].x0 == 3
    assert sum(len(trace.x) for trace in decisions(run.steps).data) == run.result.evaluations


def test_theoretical_probability_and_settings_validation():
    assert probability(10, 5) == pytest.approx(0.6065306597)
    assert probability(10, 0) == 1
    assert probability(10, 5) > probability(1, 5)
    with pytest.raises(ValueError, match="positive"):
        probability(0, 5)
    with pytest.raises(ValueError, match="Stopping temperature"):
        execute("annealing", EXAMPLE_PROBLEM, 10, 0,
                {**DEFAULT_ANNEALING, "stopping_temperature": 30})


def test_partial_comparison_and_csv(monkeypatch):
    def unavailable(*args):
        raise NotImplementedError

    monkeypatch.setitem(SOLVERS, "hill", replace(SOLVERS["hill"], solve=unavailable))
    problem = KnapsackProblem((2, 3, 4), (3, 5, 6), 6)
    runs, issues = run_comparison(problem, 30, 42, DEFAULT_ANNEALING, ("hill", "annealing"))
    assert set(runs) == {"annealing"}
    assert issues == {"hill": "Implementation pending."}
    rows = list(csv.DictReader(io.StringIO(comparison_csv(comparison_rows(problem, runs)))))
    assert rows[0]["Algorithm"] == "Simulated Annealing"
    assert rows[0]["Evaluations"] == "30"
    assert rows[0]["Gap (%)"] == ""


def test_shared_example_uses_disclosed_hand_checked_optimum():
    runs, _ = run_comparison(EXAMPLE_PROBLEM, 30, 42, DEFAULT_ANNEALING, ("annealing",))
    row = comparison_rows(EXAMPLE_PROBLEM, runs)[0]
    assert row["Exact reference"] == "Hand-checked classroom example"
    assert row["Gap (%)"] == 0


def test_exact_reference_does_not_get_heuristic_budget(monkeypatch):
    def exact(problem):
        return AlgorithmResult((1, 1, 0), 5, 8, 0, 0, 0.01, ())

    monkeypatch.setitem(SOLVERS, "dp", replace(SOLVERS["dp"], solve=exact))
    runs, issues = run_comparison(EXAMPLE_PROBLEM, 3, 42, DEFAULT_ANNEALING, ("annealing", "dp"))
    assert not issues
    rows = comparison_rows(EXAMPLE_PROBLEM, runs)
    assert rows[1]["Method"] == "Exact reference"
    assert rows[1]["Evaluations"] is rows[1]["Budget"] is None
    assert rows[1]["Gap (%)"] == 0
    assert rows[0]["Gap (%)"] == pytest.approx(100 * optimality_gap(rows[0]["Value"], 8))
    assert optimality_gap(5, 8) == 0.375
    assert optimality_gap(0, 0) == 0.0
    assert optimality_gap(9, 8) is None
    assert optimality_gap(0, None) is None


def test_safeguards_and_finite_convergence():
    big = KnapsackProblem((1, 1), (1, 1), 1_000_000)
    assert exact_cells(big) == 3_000_003
    with pytest.raises(ValueError, match="cells"):
        execute("dp", big, None, None)
    with pytest.raises(ValueError, match="Evaluation budget"):
        execute("annealing", EXAMPLE_PROBLEM, MAX_TRACE + 1, 42, trace=True)
    early = execute("annealing", EXAMPLE_PROBLEM, 100, 42, {
        **DEFAULT_ANNEALING, "cooling_schedule": "linear", "cooling_rate": 0.5
    })
    assert early.result.evaluations == 2
    assert convergence_points(early)[-1][0] == 2
    fig = convergence([("Early run", early, "#47e4ce")], optimum=8)
    assert max(fig.data[0].x) == 2
    assert fig.layout.shapes[0].y0 == 8


def test_state_invalidates_only_when_problem_changes():
    state = {}
    initialize(state)
    state["explorer_run"] = object()
    state["comparison_run"] = object()
    state["playground_run"] = object()
    state["selected_items"] = [0]
    set_problem(state, EXAMPLE_PROBLEM, "Same data")
    assert state["explorer_run"] is not None
    assert state["selected_items"] == [0]
    set_problem(state, KnapsackProblem((1,), (1,), 1), "Changed")
    assert all(state[key] is None for key in ("explorer_run", "comparison_run", "playground_run"))
    assert state["selected_items"] == [] and state["replay_step"] == 0


def app():
    at = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py", default_timeout=25).run()
    return at.radio(key="language").set_value("EN").run()


def goto(at, page):
    at.button(key=f"nav_{page}").click().run()
    assert not at.exception


def test_app_builder_solver_replay_and_stale_results():
    at = app()
    assert not at.exception
    goto(at, "Problem Builder")
    at.button(key="pack_item_0").click().run()
    assert at.session_state["selected_items"] == [0]
    at.button(key="pack_item_2").click().run()
    assert not at.exception
    assert any("Infeasible" in item.value for item in at.warning)
    goto(at, "Algorithm Explorer")
    at.selectbox(key="input_solver").select("annealing").run()
    at.number_input(key="input_explorer_budget").set_value(22)
    next(button for button in at.button if button.label == "Run solver").click().run()
    assert not at.exception
    assert at.session_state["explorer_run"][1].result.evaluations == 22
    next(button for button in at.button if button.label == "Next step").click().run()
    assert not at.exception
    assert at.slider(key="replay_step").value == 1
    assert not any("Draw " in node.value for node in at.markdown)
    next(button for button in at.button if button.label == "Next step").click().run()
    assert at.slider(key="replay_step").value == 2
    assert any("73.86%" in node.value and "22.32%" in node.value for node in at.markdown)
    assert at.get("plotly_chart")
    goto(at, "Overview")
    goto(at, "Algorithm Explorer")
    assert at.number_input(key="input_explorer_budget").value == 22
    assert at.session_state["explorer_run"] is not None
    goto(at, "Scenario Lab")
    at.button(key="scenario_1").click().run()
    assert not at.exception
    assert at.session_state["explorer_run"] is None
    assert at.session_state["selected_items"] == []
    goto(at, "Algorithm Explorer")
    assert any("Run a solver" in item.value for item in at.info)


def test_app_comparison_and_parameter_playground():
    at = app()
    goto(at, "Comparison Lab")
    at.number_input(key="input_comparison_budget").set_value(10)
    next(button for button in at.button if button.label == "Run comparison").click().run()
    assert not at.exception
    assert at.session_state["comparison_run"][2]["annealing"].result.evaluations == 10
    assert at.get("download_button")
    at.number_input(key="input_comparison_budget").set_value(15).run()
    assert any("Settings have changed" in message.value for message in at.info)
    goto(at, "Algorithm Explorer")
    at.number_input(key="input_playground_budget").set_value(10)
    next(button for button in at.button if button.label == "Run A/B experiment").click().run()
    assert not at.exception
    assert len(at.session_state["playground_run"][-1]) == 2


def test_genetic_controls_and_integrated_comparison():
    at = app()
    goto(at, "Algorithm Explorer")
    at.selectbox(key="input_solver").select("genetic").run()
    options = {"population_size": 12, "crossover_rate": 0.7, "mutation_rate": 0.1,
               "tournament_size": 2, "elitism": 0}
    for field, value in options.items():
        widget = next(w for w in at.number_input if w.label == field.replace("_", " ").capitalize())
        widget.set_value(value).run()
    next(b for b in at.button if b.label == "Run solver").click().run()
    key, run = at.session_state["explorer_run"]
    assert not at.exception and key == "genetic" and run.settings == options
    assert not run.steps
    expected = SOLVERS[key].solve(EXAMPLE_PROBLEM, 300, 42, **options)
    assert replace(run.result, elapsed_seconds=0) == replace(expected, elapsed_seconds=0)

    runs, issues = run_comparison(EXAMPLE_PROBLEM, 1000, 42, DEFAULT_ANNEALING, SOLVERS, options)
    assert not issues and set(runs) == set(SOLVERS)
    assert runs[key].settings == options
    assert all(not r.steps for r in runs.values())
    rows = list(csv.DictReader(io.StringIO(comparison_csv(comparison_rows(EXAMPLE_PROBLEM, runs)))))
    assert [row["Evaluations"] for row in rows] == ["1000", "688", "1000", ""]
    assert all(row["Optimum"] == "8" for row in rows)
    assert rows[0]["Gap (%)"] == "25.0"
    assert rows[-1]["Budget"] == rows[-1]["Seed"] == rows[-1]["Infeasible"] == ""
