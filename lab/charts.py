"""Interactive figures for observed runs and the theoretical model."""

import plotly.graph_objects as go

from lab.domain import SOLVERS, convergence_points, probability

TEAL = SOLVERS["annealing"].color
BLUE = SOLVERS["dp"].color
AMBER = SOLVERS["hill"].color
OUTCOMES = {
    "accepted_improving": ("Accepted improvement", TEAL, "triangle-up"),
    "accepted_equal": ("Accepted tie", "#85c7c1", "circle-open"),
    "accepted_worsening": ("Accepted loss", "#fbc579", "triangle-down"),
    "rejected_worsening": ("Rejected loss", AMBER, "x"),
    "infeasible": ("Infeasible", "#ff8596", "diamond-open"),
}


def layout(fig, x="", y="", height=342, legend=True):
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="#111C2E", plot_bgcolor="#111C2E",
        font=dict(family="Arial, sans-serif", color="#F1F5F9", size=15),
        height=height, margin=dict(l=28, r=24, t=34, b=36),
        legend=dict(orientation="h", y=1.02, x=0, xanchor="left", yanchor="bottom"),
        showlegend=legend, xaxis_title=x, yaxis_title=y,
        hoverlabel=dict(bgcolor="#162840", font_color="#ffffff"),
    )
    fig.update_xaxes(gridcolor="#263953", zerolinecolor="#42617b", automargin=True)
    fig.update_yaxes(gridcolor="#263953", zerolinecolor="#42617b", automargin=True)
    return fig


def convergence(series, optimum=None, reference=None):
    fig = go.Figure()
    for label, run, color in series:
        points = convergence_points(run)
        if points:
            fig.add_scatter(
                x=[point[0] for point in points], y=[point[1] for point in points],
                name=label, mode="lines+markers",
                line=dict(color=color, shape="hv", width=3, dash="dot" if label == "Configuration B" else "solid"),
                marker=dict(size=5), hovertemplate="Evaluation %{x}<br>Best value %{y}<extra>%{fullData.name}</extra>",
            )
    if len(series) > 1:
        fig.update_layout(hovermode="x unified")
    if optimum is not None:
        fig.add_hline(y=optimum, line_dash="dash", line_color=BLUE, line_width=2.5,
                      layer="below", opacity=0.78,
                      annotation_text=f"Exact optimum · {optimum}", annotation_position="bottom right", annotation_font_color=BLUE,
                      annotation_bgcolor="#17283f", annotation_borderpad=4)
    return layout(fig, "Cumulative evaluations", "Best feasible value", 390)


def trace_values(steps, selected=None):
    fig = go.Figure()
    x = [0] + [s.evaluation for s in steps]
    for name, values, color in (
        ("Current value", [0] + [s.current_value for s in steps], BLUE),
        ("Best feasible value", [0] + [s.best_value for s in steps], TEAL),
    ):
        fig.add_scatter(x=x, y=values, name=name, mode="lines",
                        line=dict(color=color, shape="hv", width=2.5))
    add_cursor(fig, selected)
    return layout(fig, "Evaluation", "Objective value")


def add_cursor(fig, selected):
    if selected:
        fig.add_vline(x=selected, line_color=AMBER, line_width=2, line_dash="dot", opacity=0.95)


def temperatures(steps, selected=None):
    fig = go.Figure(go.Scatter(x=[s.evaluation for s in steps], y=[s.temperature for s in steps],
                               name="Temperature", line=dict(color=TEAL, width=3)))
    add_cursor(fig, selected)
    return layout(fig, "Evaluation", "Temperature", 285, False)


def decisions(steps, selected=None):
    fig = go.Figure()
    for outcome, (label, color, symbol) in OUTCOMES.items():
        group = [step for step in steps if step.outcome == outcome]
        if group:
            fig.add_scatter(x=[s.evaluation for s in group], y=[label] * len(group),
                            customdata=[s.candidate_weight for s in group], name=label,
                            mode="markers", marker=dict(color=color, symbol=symbol, size=8),
                            hovertemplate="Evaluation %{x}<br>Candidate weight %{customdata}<extra>%{y}</extra>")
    fig.update_yaxes(categoryorder="array", categoryarray=[item[0] for item in OUTCOMES.values()])
    add_cursor(fig, selected)
    return layout(fig, "Evaluation", height=300, legend=False)


def acceptance_curve(temperature, loss):
    low, high = max(temperature / 100, 0.000001), max(temperature * 5, loss * 4, 2.0)
    x = [low * (high / low) ** (i / 100) for i in range(101)]
    fig = go.Figure()
    fig.add_scatter(x=x, y=[probability(t, loss) for t in x], mode="lines",
                    line=dict(color=TEAL, width=3), name="Acceptance curve",
                    hovertemplate="Temperature %{x:.3g}<br>Probability %{y:.2%}<extra></extra>")
    fig.add_scatter(x=[temperature], y=[probability(temperature, loss)], mode="markers",
                    marker=dict(color=AMBER, size=13, line=dict(color="#0c1424", width=2)), name="Selected temperature",
                    hovertemplate="Selected T %{x:.3g}<br>Probability %{y:.2%}<extra></extra>")
    fig.update_xaxes(type="log", dtick=1)
    fig.add_vline(x=temperature, line_color=AMBER, line_dash="dot", opacity=0.8)
    fig.update_yaxes(tickformat=".0%", range=[-0.025, 1.06])
    return layout(fig, "Temperature (log scale)", "Acceptance probability", 410)


def comparison_bars(runs, runtime=False):
    labels = [SOLVERS[key].label for key in runs]
    values = [run.result.elapsed_seconds * 1000 if runtime else run.result.total_value for run in runs.values()]
    fig = go.Figure(go.Bar(
        y=labels, x=values, orientation="h", marker_color=[SOLVERS[key].color for key in runs],
        hovertemplate="%{y}<br>%{x:.4g}<extra></extra>",
    ))
    fig.update_yaxes(autorange="reversed")
    return layout(fig, "Elapsed time (ms)" if runtime else "Best feasible value",
                  height=max(245, 110 + 53 * len(runs)), legend=False)
