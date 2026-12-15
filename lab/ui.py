"""Shared presentation components for the lab."""

from html import escape
from pathlib import Path

import streamlit as st

from lab.i18n import french, localize_chart, number, tr

FRENCH_STYLES = """<style>
.lab-brand {font-size:.98rem}
.lab-mark {white-space:nowrap;flex-shrink:0}
.stMain .lab-fig-label strong {white-space:nowrap}
.hero h1 {font-size:clamp(2.3rem,4vw,4.4rem)}
.pathway small {line-height:1.2}
.lab-fig-label {font-size:.88rem}
.st-key-workspace_navigation button p {font-size:.94rem}

@media(max-width:1450px){
  .stMain [class*="st-key-piece_"] .lab-value {gap:.3rem}
  .stMain [class*="st-key-piece_"] .item-chip {width:2rem;height:2rem}
  .stMain [class*="st-key-piece_"] .lab-idle {font-size:.85rem}
  .stMain .instrument {padding-block:.7rem}
  .stMain .st-key-manual .lab-readout b {font-size:1.4rem}
  .stMain [class*="st-key-piece_"] button p {font-size:.95rem}
  .stMain .st-key-manual .lab-readout span {font-size:.87rem}
  .pathway small {font-size:.85rem;display:flex;align-items:end;min-height:2.4em}
  .stMain .st-key-console .lab-note {font-size:.93rem}
  .stMain .st-key-console label p {font-size:.95rem}
  .stMain .st-key-manual .lab-readout {grid-template-columns:1fr .75fr .9fr 1.25fr}
}
</style>"""

STYLES = "<style>.st-key-study_link b:first-of-type{color:var(--accent)}\n" + Path(__file__).with_name("studio.css").read_text("utf-8-sig") + "</style>"
PROJECTOR = """<style>
.stMain :is(p, .lab-note, .lab-fig-label, .lab-table, .lab-readout span, .pathway small) {font-size:1.13rem}
.stMain .lab-heading p {display:none}
.stMain .lab-heading h1 {font-size:2.8rem}
.stMain button p {font-size:1.08rem}
.stMain .lab-readout b {font-size:1.9rem}
</style>"""


def heading(title, description):
    st.markdown(
        f'<div class="lab-heading"><h1>{escape(title)}</h1><p>{escape(description)}</p></div>',
        unsafe_allow_html=True,
    )


def readout(items):
    cells = "".join(
        f'<div class="{css}"><span>{escape(tr(str(label)))}</span><b>{escape(number(str(value)))}</b></div>'
        for label, value, css in items
    )
    st.markdown(f'<div class="lab-readout">{cells}</div>', unsafe_allow_html=True)


ITEM_COLORS = ("#2DD4BF", "#93C5FD", "#A78BFA", "#F59E0B")


def weight_container(problem, bits, weight):
    """Draw a proportional load, separating excess from the capacity region."""
    scale = max(problem.capacity, weight)
    capacity_x = 600 * problem.capacity / scale
    cursor = 0
    segments, legend = [], []
    for index, (bit, item_weight) in enumerate(zip(bits, problem.weights), start=1):
        if bit:
            width = 600 * item_weight / scale
            color = ITEM_COLORS[(index - 1) % len(ITEM_COLORS)]
            segments.append(
                f'<rect x="{cursor:.4f}" y="4" width="{width:.4f}" height="49" fill="{color}" stroke="#111c2e" stroke-width="1">'
                f'<title>{tr("Item")} {index}, {tr("weight")} {number(item_weight, ",")}</title></rect>'
            )
            if width > 40:
                segments.append(f'<text x="{cursor + width/2}" y="34" fill="#081625" '
                                f'font-size="17" text-anchor="middle" font-weight="700">{index:02}</text>')
            legend.append((color, f"{tr('Item')} {index} · {number(item_weight, ',')}"))
            cursor += width
    if weight > problem.capacity:
        segments.append(
            f'<rect x="{capacity_x:.4f}" y="4" width="{600-capacity_x:.4f}" height="49" '
            f'fill="#641a2d" fill-opacity=".46" stroke="#ff9fab" stroke-width="2"><title>{tr("Excess weight")}</title></rect>'
        )
    labels = "".join(f'<span><i class="lab-swatch" style="background:{color}"></i>{name}</span>'
                     for color, name in legend[:8])
    if len(legend) > 8:
        labels += f'<span>+{len(legend)-8} {tr("items")}</span>'
    st.markdown(
        f'<div class="lab-fig"><div class="lab-fig-label"><strong>{tr("Knapsack load")}</strong>'
        f'<span>{tr("Weight")} · {number(weight, ",")} / {number(problem.capacity, ",")}</span></div>'
        f'<svg viewBox="0 0 600 57" role="img" aria-label="{tr("Load {} out of capacity {}", weight, problem.capacity)}">'
        f'<rect x="0" y="4" width="{capacity_x:.4f}" height="49" fill="#253951" stroke="#48607a"/>'
        f'{"".join(segments)}<line x1="{min(capacity_x,599):.4f}" x2="{min(capacity_x,599):.4f}" '
        'y1="1" y2="56" stroke="#f0f7ff" stroke-width="2" stroke-dasharray="3 2"/></svg>'
        f'<div class="lab-bar-legend">{labels or tr("Empty")}<span>┊ {tr("Capacity limit")}</span>'
        f'<span>{tr("Overweight") if weight > problem.capacity else ""}</span></div></div>',
        unsafe_allow_html=True,
    )


def probability_scale(threshold, draw=None):
    edge = threshold * 600
    marker = ""
    if draw is not None:
        x = max(3, min(597, draw * 600))
        marker = (f'<path d="M{x-5:.3f} 1 L{x+5:.3f} 1 L{x:.3f} 9 Z" fill="#fff2ba"/>'
                  f'<line x1="{x:.3f}" x2="{x:.3f}" y1="8" y2="31" stroke="#fff2ba" stroke-width="3"/>')
    draw_label = f'<strong>{tr("Draw")} {number(draw, ".2%")}</strong>' if draw is not None else ""
    draw_description = f", {tr('recorded draw')} {number(draw, '.4%')}" if draw is not None else ""
    st.markdown(
        f'<div class="lab-fig"><div class="lab-fig-label">'
        f'<strong class="lab-label-accept">{tr("Accept below")} {number(threshold, ".2%")}</strong>'
        f'{draw_label}<span class="lab-label-reject">{tr("Reject at or above")} {number(threshold, ".2%")}</span></div>'
        f'<svg viewBox="0 0 600 33" role="img" aria-label="{tr("Acceptance cutoff")} {number(threshold, ".4%")}{draw_description}">'
        f'<rect y="10" width="{edge:.4f}" height="19" fill="#277b70"/>'
        f'<rect x="{edge:.4f}" y="10" width="{600-edge:.4f}" height="19" fill="#704c40"/>'
        f'<line x1="{edge:.4f}" x2="{edge:.4f}" y1="8" y2="32" stroke="#f2f7ff" stroke-width="2"/>{marker}'
        f'</svg><div class="lab-fig-label"><span>0{tr("%")}</span><span>100{tr("%")}</span></div></div>',
        unsafe_allow_html=True,
    )


def plot(fig, key):
    localize_chart(fig)
    if st.session_state.get("projector"):
        fig.update_layout(font_size=18, legend_font_size=16)
        fig.update_xaxes(tickfont_size=16)
        fig.update_yaxes(tickfont_size=16)
        if french() and fig.data and fig.data[0].type == "bar":
            fig.update_xaxes(title_font_size=17)
            fig.update_yaxes(tickfont_size=14)
    st.plotly_chart(fig, width="stretch", theme=None, key=key,
                    config={"displaylogo": False, "responsive": True, "locale": "fr" if french() else "en"})


def packing_panel(problem, bits, weight, value):
    weight_container(problem, bits, weight)
    remaining = problem.capacity - weight
    readout([
        ("Selected value", f"{value:,}", "lab-best"), ("Weight", f"{weight:,}", ""),
        ("Remaining" if remaining >= 0 else "Excess", f"{abs(remaining):,}", ""),
        ("Utilization", f"{weight / problem.capacity:.1%}", ""),
    ])
    if remaining >= 0:
        st.success(tr("Feasible · selected weight is within capacity."))
    else:
        st.warning(tr("Infeasible · selected weight exceeds capacity by {:,}.", -remaining))
    with st.expander(tr("Binary vector · item order")):
        st.code(" ".join(str(bit) for bit in bits), language=None)


def display_table(rows, **kwargs):
    """Keep source column names stable, translating only their display labels."""
    columns = rows.columns if hasattr(rows, "columns") else rows[0].keys()
    config = {key: tr(key) for key in columns}
    config.update(kwargs.pop("column_config", {}))
    st.dataframe(rows, column_config=config, **kwargs)


def item_rows(problem, bits=None):
    rows = []
    for index, (weight, value) in enumerate(zip(problem.weights, problem.values), start=1):
        row = {"Item": index, "Weight": weight, "Value": value,
               "Value / weight": round(value / weight, 3)}
        if bits is not None:
            row["Selected"] = bool(bits[index - 1])
        rows.append(row)
    return rows


def navigate(page):
    st.session_state["navigation"] = page
