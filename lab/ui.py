"""Shared presentation components for the lab."""

from html import escape
from pathlib import Path

import streamlit as st

STYLES = "<style>" + Path(__file__).with_name("studio.css").read_text("utf-8-sig") + "</style>"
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
        f'<div class="{css}"><span>{escape(str(label))}</span><b>{escape(str(value))}</b></div>'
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
                f'<title>Item {index}, weight {item_weight}</title></rect>'
            )
            if width > 40:
                segments.append(f'<text x="{cursor + width/2}" y="34" fill="#081625" '
                                f'font-size="17" text-anchor="middle" font-weight="700">{index:02}</text>')
            legend.append((color, f"Item {index} · {item_weight}"))
            cursor += width
    if weight > problem.capacity:
        segments.append(
            f'<rect x="{capacity_x:.4f}" y="4" width="{600-capacity_x:.4f}" height="49" '
            'fill="#641a2d" fill-opacity=".46" stroke="#ff9fab" stroke-width="2"><title>Excess weight</title></rect>'
        )
    labels = "".join(f'<span><i class="lab-swatch" style="background:{color}"></i>{name}</span>'
                     for color, name in legend[:8])
    if len(legend) > 8:
        labels += f'<span>+{len(legend)-8} items</span>'
    st.markdown(
        f'<div class="lab-fig"><div class="lab-fig-label"><strong>Knapsack load</strong>'
        f'<span>{weight:,} / {problem.capacity:,} weight</span></div>'
        f'<svg viewBox="0 0 600 57" role="img" aria-label="Load {weight} out of capacity {problem.capacity}">'
        f'<rect x="0" y="4" width="{capacity_x:.4f}" height="49" fill="#253951" stroke="#48607a"/>'
        f'{"".join(segments)}<line x1="{min(capacity_x,599):.4f}" x2="{min(capacity_x,599):.4f}" '
        'y1="1" y2="56" stroke="#f0f7ff" stroke-width="2" stroke-dasharray="3 2"/></svg>'
        f'<div class="lab-bar-legend">{labels or "Empty"}<span>┊ Capacity limit</span>'
        f'{"<span>Overweight</span>" if weight > problem.capacity else ""}</div></div>',
        unsafe_allow_html=True,
    )


def probability_scale(threshold, draw=None):
    edge = threshold * 600
    marker = ""
    if draw is not None:
        x = max(3, min(597, draw * 600))
        marker = (f'<path d="M{x-5:.3f} 1 L{x+5:.3f} 1 L{x:.3f} 9 Z" fill="#fff2ba"/>'
                  f'<line x1="{x:.3f}" x2="{x:.3f}" y1="8" y2="31" stroke="#fff2ba" stroke-width="3"/>')
    draw_label = f'<strong>Draw {draw:.2%}</strong>' if draw is not None else ""
    draw_description = f", recorded draw {draw:.4%}" if draw is not None else ""
    st.markdown(
        f'<div class="lab-fig"><div class="lab-fig-label">'
        f'<strong class="lab-label-accept">Accept below {threshold:.2%}</strong>'
        f'{draw_label}<span class="lab-label-reject">Reject at or above {threshold:.2%}</span></div>'
        f'<svg viewBox="0 0 600 33" role="img" aria-label="Acceptance cutoff {threshold:.4%}{draw_description}">'
        f'<rect y="10" width="{edge:.4f}" height="19" fill="#277b70"/>'
        f'<rect x="{edge:.4f}" y="10" width="{600-edge:.4f}" height="19" fill="#704c40"/>'
        f'<line x1="{edge:.4f}" x2="{edge:.4f}" y1="8" y2="32" stroke="#f2f7ff" stroke-width="2"/>{marker}'
        '</svg><div class="lab-fig-label"><span>0%</span><span>100%</span></div></div>',
        unsafe_allow_html=True,
    )


def plot(fig, key):
    if st.session_state.get("projector"):
        fig.update_layout(font_size=18, legend_font_size=16)
        fig.update_xaxes(tickfont_size=16)
        fig.update_yaxes(tickfont_size=16)
    st.plotly_chart(fig, width="stretch", theme=None, key=key,
                    config={"displaylogo": False, "responsive": True})


def packing_panel(problem, bits, weight, value):
    weight_container(problem, bits, weight)
    remaining = problem.capacity - weight
    readout([
        ("Selected value", f"{value:,}", "lab-best"), ("Weight", f"{weight:,}", ""),
        ("Remaining" if remaining >= 0 else "Excess", f"{abs(remaining):,}", ""),
        ("Utilization", f"{weight / problem.capacity:.1%}", ""),
    ])
    if remaining >= 0:
        st.success("Feasible · selected weight is within capacity.")
    else:
        st.warning(f"Infeasible · selected weight exceeds capacity by {-remaining:,}.")
    with st.expander("Binary vector · item order"):
        st.code(" ".join(str(bit) for bit in bits), language=None)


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
