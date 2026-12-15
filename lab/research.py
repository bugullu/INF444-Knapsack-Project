"""Read-only figures from the final study. No solver execution."""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from lab.i18n import error_text, tr

from lab.charts import layout
from lab.domain import SOLVERS
from lab.ui import plot

STUDY = Path(__file__).resolve().parents[1] / "results" / "final_study"
FILES = ("raw_heuristic_runs.csv", "dynamic_programming_reference.csv",
         "convergence_checkpoints.csv", "study_metadata.json")
COLORS = {solver.label: solver.color for solver in SOLVERS.values() if not solver.exact}


@st.cache_data(show_spinner=False)
def load_study():
    runs, exact, checkpoints = [pd.read_csv(STUDY / name) for name in FILES[:3]]
    references = exact.set_index("instance_id").dp_optimal_value
    if (len(runs) != 324 or len(references) != 36 or not references.index.is_unique
            or not runs.source.eq("experiment").all() or not runs.evaluations.eq(1000).all()
            or not runs.instance_id.map(references).eq(runs.optimal_value).all()
            or set(runs.algorithm) != set(COLORS)):
        raise ValueError("The study files do not match the final protocol.")
    return runs, checkpoints


def summarize(runs):
    stats = runs.assign(hit=runs.total_value.eq(runs.optimal_value) * 100,
                        ms=runs.elapsed_seconds * 1000, kib=runs.peak_memory_bytes / 1024)
    return stats.groupby("algorithm").agg(
        gap=("optimality_gap_percent", "mean"), exact=("hit", "mean"),
        runtime=("ms", "median"), allocation=("kib", "mean")
    ).sort_values("gap")


def bars(stats, metric, axis, suffix, precision=2):
    values = stats[metric]
    fig = go.Figure(go.Bar(
        x=values.tolist(), y=values.index.tolist(), orientation="h", width=.46,
        marker_color=[COLORS[name] for name in values.index],
        text=[f"{v:.{precision}f}{suffix}" for v in values], textposition="outside",
        textfont=dict(size=17, color="#F1F5F9"), cliponaxis=False,
        hovertemplate="%{y} · %{text}<extra></extra>",
    ))
    fig.update_xaxes(range=[0, values.max()*1.32])
    fig.update_yaxes(autorange="reversed")
    return layout(fig, axis, height=315, legend=False)


def quality_lines(data, column, metric, axis):
    means = data.groupby([column, "algorithm"])[metric].mean().unstack()
    fig = go.Figure()
    for name, color in COLORS.items():
        fig.add_scatter(x=means.index.tolist(), y=means[name].tolist(), name=name,
                        mode="lines+markers", line=dict(color=color, width=3),
                        marker_size=8, hovertemplate="%{y:.2f}%<extra>%{fullData.name}</extra>")
    fig.update_layout(hovermode="x unified")
    fig.update_yaxes(range=[0 if column == "checkpoint" else 45, 103], ticksuffix="%")
    if column != "checkpoint":
        fig.update_xaxes(tickvals=means.index.tolist())
    return layout(fig, axis, "Mean share of optimum", 375)


def research():
    try:
        runs, checkpoints = load_study()
    except (OSError, ValueError, KeyError) as error:
        st.error(f"{tr('Final study unavailable.')} {error_text(error)}")
        return
    stats = summarize(runs)
    st.markdown(
        f'<div class="paper"><div class="eyebrow">{tr("Research results &nbsp; / &nbsp; Final study")}</div>'
        f'<h1>{tr("How close can search get?")}</h1>'
        f'<p>{tr("36 synthetic instances · 324 saved runs · 1,000 evaluations each · Dynamic Programming supplied every optimum.")}</p></div>',
        unsafe_allow_html=True)
    views = ["Optimality gap", "Problem size", "Capacity", "Convergence", "Resources"]
    view = st.radio(tr("Study figure"), views,
                    key="study_view", format_func={k: tr(k) for k in views}.get, horizontal=True, label_visibility="collapsed")
    if view == "Resources":
        st.subheader(tr("Hill Climbing used the least time and Python memory"))
        left, right = st.columns(2)
        with left:
            plot(bars(stats.sort_values("runtime"), "runtime", "Median runtime (ms)", "", 3), "time")
        with right:
            plot(bars(stats.sort_values("allocation"), "allocation", "Mean peak allocation (KiB)", ""), "memory")
        st.write(tr("Peak Python allocation was tracked with tracemalloc in 36 separate seed-11 replays per method. "
                 "Total process memory was outside the measurement. Timings exclude memory tracing."))
    elif view == "Optimality gap":
        st.subheader(tr("Annealing came closest on average"))
        plot(bars(stats, "gap", "Mean gap to the exact optimum · lower is better", "%"), "gap")
        st.markdown(tr(
            "**Genetic Algorithm** reached the exact optimum most often ({:.2f}% of runs). "
            "**Simulated Annealing** matched it in {:.2f}% of runs and had smaller misses on average.",
            stats.loc["Genetic Algorithm", "exact"], stats.loc["Simulated Annealing", "exact"]))
    elif view == "Convergence":
        st.subheader(tr("How quickly did each search improve?"))
        plot(quality_lines(checkpoints, "checkpoint", "quality_percent", "Evaluations"), "study_curve")
        st.write(tr("Each point averages 108 runs per method. The study recorded best feasible values every 50 evaluations."))
    else:
        size = view == "Problem size"
        st.subheader(tr("The genetic search lost ground on larger problems") if size
                     else tr("All three methods improved with more room"))
        plot(quality_lines(runs, "item_count" if size else "nominal_capacity_ratio",
                           "solution_quality_percent", "Number of items" if size
                           else "Target capacity / total item weight"), "study_quality")
        st.write(tr("Each size averages 27 runs per method across three capacity ratios.") if size else
                 tr("Each ratio averages 36 runs per method across four sizes. Capacity was rounded to a whole weight."))
    with st.expander(tr("Study design, limitations and source files")):
        st.write(tr("These saved results are independent of live runs. Each size and ratio pair used three synthetic "
                 "instances and seeds 11, 22 and 33. The sample and settings limit generalization. "
                 "Timings depend on the study machine (Linux, Python 3.13.5). DP used table states outside the candidate budget."))
        st.write(tr("Annealing started at 10. Study cooling was geometric at 0.993 with a 1e−9 stop. "
                 "Live defaults use 0.99 and 0.01 and can stop early. The GA pilot compared three configurations "
                 "and selected population 40, crossover 0.8, mutation 1/n, tournament 3 and one elite."))
        st.dataframe(stats.rename(index=tr).rename_axis(tr("Algorithm")).rename(columns={"gap": "Mean gap (%)", "exact": "Exact hits (%)",
                                           "runtime": "Median ms", "allocation": "Mean peak KiB"}).rename(columns=tr))
        for name in FILES:
            path = STUDY / name
            if path.is_file():
                st.download_button(tr("Download {}", name), path.read_bytes(), file_name=name, on_click="ignore")

