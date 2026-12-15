"""Cross-check the read-only figures against the team's final study."""

import pytest

from lab.research import COLORS, bars, load_study, quality_lines, summarize


def test_study_statistics_and_reference():
    runs, checkpoints = load_study()
    assert len(runs) == 324
    assert runs.instance_id.nunique() == 36
    assert runs.groupby("algorithm").size().eq(108).all()
    assert runs.groupby("algorithm").peak_memory_bytes.count().eq(36).all()
    assert runs.loc[runs.peak_memory_bytes.notna(), "seed"].eq(11).all()
    assert runs.evaluations.eq(1000).all()
    assert len(checkpoints) == 21 * len(runs)
    stats = summarize(runs)
    expected = {
        "Hill Climbing": (34.08, 0, 9.507, 6.85),
        "Simulated Annealing": (5.20, 6.48, 11.807, 10.10),
        "Genetic Algorithm": (12.08, 10.19, 14.943, 74.80),
    }
    for label, values in expected.items():
        assert tuple(stats.loc[label]) == pytest.approx(values, abs=.005)
    chart = bars(stats, "gap", "Mean gap", "%")
    assert list(chart.data[0].text) == ["5.20%", "12.08%", "34.08%"]
    assert list(chart.data[0].marker.color) == [COLORS[name] for name in stats.index]


def test_study_figures_use_normalized_quality_and_nominal_ratios():
    runs, checkpoints = load_study()
    stats = summarize(runs)
    for data, column, metric, ticks in (
        (runs, "item_count", "solution_quality_percent", [20, 50, 100, 150]),
        (runs, "nominal_capacity_ratio", "solution_quality_percent", [.3, .5, .7]),
        (checkpoints, "checkpoint", "quality_percent", list(range(0, 1001, 50))),
    ):
        chart = quality_lines(data, column, metric, column)
        assert len(chart.data) == 3
        for trace in chart.data:
            assert list(trace.x) == ticks
            assert trace.line.color == COLORS[trace.name]
            if column == "checkpoint":
                assert trace.y[0] == 0
                assert trace.y[-1] == pytest.approx(100 - stats.loc[trace.name, "gap"])
                assert list(trace.y) == sorted(trace.y)
            else:
                assert sum(trace.y) / len(ticks) == pytest.approx(100 - stats.loc[trace.name, "gap"])

