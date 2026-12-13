"""Shared presentation components for the lab."""

from html import escape

import streamlit as st

STYLES = """
<style>
.stMainBlockContainer {max-width:90rem; padding:3rem clamp(1rem,3vw,2.75rem) 3rem;}
.lab-brand {display:flex; gap:.75rem; align-items:center; margin:.1rem 0 .8rem; font-size:1rem; line-height:1.28;}
.lab-brand b {color:#f2f7ff;}
.lab-mark {display:grid; place-items:center; min-width:2.65rem; height:2.65rem; border:1px solid #3d727d;
  border-radius:.65rem; background:#16343f; color:#83f3e1; font-weight:750;}
.st-key-workspace_navigation [role="button"], .st-key-workspace_navigation button {text-align:left; justify-content:flex-start; min-height:2.55rem;}
.st-key-workspace_navigation button {padding:.45rem .8rem;}
.lab-heading {border-bottom:1px solid #263a53; padding-bottom:.8rem; margin:0 0 .15rem;}
.lab-heading h1 {font-size:clamp(1.65rem,3vw,2.45rem); line-height:1.12; letter-spacing:-.035em;
  margin:0 0 .3rem; padding:0; color:#f0f6ff;}
.lab-heading p {max-width:75ch; font-size:1rem; color:#bbccdf; margin:0;}
[role="tab"][aria-selected="true"], [role="tab"][aria-selected="true"] p {color:#76f0de !important;}
.stMain h3 {font-size:1.36rem; line-height:1.28; padding:.12rem 0 .35rem;}
.lab-heading + div {margin-top:.35rem;}
.st-key-workspace_navigation button > div {width:100%; text-align:left;}
.st-key-workspace_navigation button p {font-weight:600;}
.lab-method {display:flex; gap:.6rem; align-items:center; margin:.25rem 0 .6rem;}
.lab-method b {color:#edf4fe; font-size:.98rem;}
.lab-dot {flex:0 0 .6rem; height:.6rem; border-radius:50%;}
.lab-status {font-size:.84rem; margin-left:auto; color:#c2d1e3;}
.lab-positive {color:#83f3df;}
.lab-value {display:flex; flex-wrap:wrap; gap:.45rem; align-items:center; justify-content:space-between;}
.lab-value strong {font-size:1.18rem; color:#f2f7ff;}
.lab-note {color:#bfcee1;font-size:.94rem;line-height:1.45;}
.lab-fig {border-radius:.6rem; padding:.55rem .7rem; background:#122136; border:1px solid #2c425e;}
.lab-fig svg {display:block; width:100%; height:auto; overflow:visible;}
.lab-fig-label {display:flex; justify-content:space-between; gap:.6rem; flex-wrap:wrap; font-size:.9rem; color:#cfdef0;}
.lab-label-accept {color:#83f3df;}
.lab-label-reject {color:#ffd39a;}
.lab-selected {color:#83f3df;font-weight:700;}
.lab-idle {color:#c2d1e3;}
.lab-item-title {color:#edf4fe; font-weight:720;}
.lab-item-data {color:#bfcee1; margin:.2rem 0 .3rem; font-size:.9rem;}
.lab-step {border-left:4px solid var(--step-color); background:#15263d; padding:.65rem .85rem; border-radius:.4rem;}
.lab-step strong {color:#f2f7ff;}
.lab-step p {margin:.3rem 0 0;color:#d7e4f4;}
.lab-readout {display:grid;grid-template-columns:repeat(auto-fit,minmax(6rem,1fr));gap:.45rem;margin:.1rem 0;}
.lab-readout span {display:block;color:#bbccdf;font-size:.82rem;}
.lab-readout b {display:block;color:#edf4fe;font-size:1.25rem;line-height:1.35;overflow-wrap:anywhere;}
.lab-readout div {background:#142438;border:1px solid #2c425e;border-radius:.45rem;padding:.4rem .55rem;}
.lab-readout .lab-current b {color:#8fbfff;}
.lab-readout .lab-best b {color:#81eddc;}
.lab-swatch {display:inline-block;width:.66rem;height:.66rem;border-radius:.15rem;margin-right:.23rem;}
.lab-bar-legend {display:flex;gap:.45rem .8rem;flex-wrap:wrap;color:#d6e4f5;font-size:.82rem;}
.stPlotlyChart {border:1px solid #2c425e;border-radius:.6rem;overflow:hidden;}
</style>
"""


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


ITEM_COLORS = ("#47e4ce", "#72aaff", "#c19aff", "#f2c27d")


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
                f'<rect x="{cursor:.4f}" y="4" width="{width:.4f}" height="28" fill="{color}">'
                f'<title>Item {index}, weight {item_weight}</title></rect>'
            )
            legend.append((color, f"Item {index} · {item_weight}"))
            cursor += width
    if weight > problem.capacity:
        segments.append(
            f'<rect x="{capacity_x:.4f}" y="4" width="{600-capacity_x:.4f}" height="28" '
            'fill="#641a2d" fill-opacity=".46" stroke="#ff9fab" stroke-width="2"><title>Excess weight</title></rect>'
        )
    labels = "".join(f'<span><i class="lab-swatch" style="background:{color}"></i>{name}</span>'
                     for color, name in legend[:8])
    if len(legend) > 8:
        labels += f'<span>+{len(legend)-8} items</span>'
    st.markdown(
        f'<div class="lab-fig"><div class="lab-fig-label"><strong>Capacity container</strong>'
        f'<span>{weight:,} / {problem.capacity:,} weight</span></div>'
        f'<svg viewBox="0 0 600 36" role="img" aria-label="Load {weight} out of capacity {problem.capacity}">'
        f'<rect x="0" y="4" width="{capacity_x:.4f}" height="28" fill="#253951" stroke="#48607a"/>'
        f'{"".join(segments)}<line x1="{min(capacity_x,599):.4f}" x2="{min(capacity_x,599):.4f}" '
        'y1="1" y2="35" stroke="#f0f7ff" stroke-width="2" stroke-dasharray="3 2"/></svg>'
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
    st.plotly_chart(fig, width="stretch", theme=None, key=key,
                    config={"displaylogo": False, "responsive": True})


def packing_panel(problem, bits, weight, value):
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
    weight_container(problem, bits, weight)
    st.caption("Binary vector · item order")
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
