"""Verify language switching with real Streamlit sessions and study data."""

import json
from pathlib import Path

from streamlit.testing.v1 import AppTest


def start():
    return AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py", default_timeout=25).run()


def switch(app, language):
    app.radio(key="language").set_value(language).run()
    assert not app.exception


def navigate(app, page):
    app.button(key=f"nav_{page}").click().run()
    assert not app.exception


def click(app, label):
    next(button for button in app.button if button.label == label).click().run()
    assert not app.exception


def test_french_default_bilingual_navigation_and_scenario():
    app = start()
    assert app.radio(key="language").value == "FR"
    assert any("Valeur maximale." in node.value for node in app.markdown)
    pages = {
        "Overview": "Accueil",
        "Problem Builder": "Construction du problème",
        "Algorithm Explorer": "Exploration des algorithmes",
        "Comparison Lab": "Comparaison des méthodes",
        "Scenario Lab": "Scénarios expérimentaux",
        "Research Results": "Résultats expérimentaux",
    }
    for lang in ("FR", "EN"):
        switch(app, lang)
        for page, translated in pages.items():
            assert app.button(key=f"nav_{page}").label == (translated if lang == "FR" else page)
            navigate(app, page)
            assert app.session_state["navigation"] == page
    navigate(app, "Scenario Lab")
    app.button(key="scenario_4").click().run()
    problem = app.session_state["problem"]
    assert problem.item_count == 90
    switch(app, "FR")
    assert app.session_state["problem"] == problem
    assert app.button(key="scenario_4").disabled
    assert "Grande instance aléatoire" in app.button(key="scenario_4").label


def test_switch_preserves_packing_annealing_and_replay():
    app = start()
    navigate(app, "Problem Builder")
    app.button(key="pack_item_0").click().run()
    switch(app, "EN")
    assert app.session_state["selected_items"] == [0]
    navigate(app, "Algorithm Explorer")
    app.selectbox(key="input_solver").select("annealing").run()
    app.number_input(key="input_explorer_budget").set_value(22)
    click(app, "Run solver")
    click(app, "Next step")
    click(app, "Next step")
    saved = app.session_state["explorer_run"]
    assert saved[1].steps[1].outcome == "accepted_worsening"
    for lang in ("FR", "EN"):
        switch(app, lang)
        assert app.session_state["explorer_run"] == saved
        assert app.slider(key="replay_step").value == 2
        assert app.selectbox(key="input_solver").value == "annealing"
        assert app.number_input(key="input_explorer_budget").value == 22
        content = " ".join(node.value for node in app.markdown)
        expected = ("Dégradation acceptée", "73,86", "22,32") if lang == "FR" else (
            "Accepted loss", "73.86%", "22.32%")
        assert all(text in content for text in expected)


def test_genetic_settings_and_comparison_survive_language_switch():
    app = start()
    navigate(app, "Comparison Lab")
    app.number_input(key="comparison_population").set_value(16)
    app.number_input(key="input_comparison_budget").set_value(1000)
    click(app, "Comparer")
    saved = app.session_state["comparison_run"]
    assert saved[2]["genetic"].settings["population_size"] == 16
    assert saved[2]["dp"].result.total_value == 8
    assert saved[2]["annealing"].result.evaluations == 688
    switch(app, "EN")
    assert app.session_state["comparison_run"] == saved
    assert app.number_input(key="comparison_population").value == 16
    assert not app.info


def test_research_switch_keeps_values_and_selected_figure():
    app = start()
    navigate(app, "Research Results")
    for lang in ("FR", "EN"):
        switch(app, lang)
        chart = json.loads(app.get("plotly_chart")[0].proto.spec)["data"][0]
        assert [round(x, 2) for x in chart["x"]] == [5.20, 12.08, 34.08]
        if lang == "FR":
            assert chart["y"][0] == "Recuit simulé"
            assert "5,20" in chart["text"][0]
        else:
            assert chart["y"][0] == "Simulated Annealing"
            assert chart["text"][0] == "5.20%"
    app.radio(key="study_view").set_value("Capacity").run()
    switch(app, "FR")
    assert app.radio(key="study_view").value == "Capacity"

