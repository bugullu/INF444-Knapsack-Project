"""Streamlit entry point for Knapsack Optimization Lab."""

import streamlit as st

from lab.i18n import dimensions, french, problem_name, tr

from lab.domain import probe_solvers
from lab.explorer import explorer
from lab.pages import builder, comparison, overview, scenario_lab
from lab.state import initialize
from lab.ui import FRENCH_STYLES, PROJECTOR, STYLES, navigate
from lab.research import research

PAGES = ("Overview", "Problem Builder", "Algorithm Explorer", "Comparison Lab", "Scenario Lab", "Research Results")


@st.cache_data(show_spinner=False)
def solver_statuses():
    return probe_solvers()


def main():
    st.set_page_config(page_title=tr("Knapsack Optimization Lab"), layout="wide", initial_sidebar_state="expanded")
    st.markdown(STYLES, unsafe_allow_html=True)
    if french():
        st.markdown(FRENCH_STYLES, unsafe_allow_html=True)
    state = st.session_state
    initialize(state)
    statuses = solver_statuses()
    page = state.setdefault("navigation", "Overview")
    with st.sidebar:
        st.markdown(
            '<div class="lab-brand"><span class="lab-mark">0–1</span>'
            + ('<span>Laboratoire d’optimisation<br><b>du sac à dos</b></span></div>' if french()
               else '<span>Knapsack<br><b>Optimization Lab</b></span></div>'),
            unsafe_allow_html=True,
        )
        with st.container(key="workspace_navigation"):
            icons = ("home", "inventory_2", "science", "monitoring", "grid_view", "auto_stories")
            for name, icon in zip(PAGES, icons):
                st.button(tr(name), key=f"nav_{name}", icon=f":material/{icon}:", type="primary" if page == name else "secondary",
                          width="stretch", on_click=navigate, args=(name,))
        st.space("small")
        st.caption(tr("ACTIVE PROBLEM"))
        st.markdown(f"**{problem_name(state.problem_label)}**")
        st.caption(dimensions(state.problem))
        st.space("small")
        st.radio("Langue / Language", ("FR", "EN"), horizontal=True, key="language",
                 label_visibility="collapsed")
        if st.toggle(tr("Presentation mode"), key="projector"):
            st.markdown(PROJECTOR, unsafe_allow_html=True)
        else:
            st.caption(tr("INF444 · Artificial Intelligence"))

    problem = state.problem
    if page == "Overview":
        overview(problem, statuses)
    elif page == "Problem Builder":
        builder(problem)
    elif page == "Algorithm Explorer":
        explorer(problem, statuses)
    elif page == "Comparison Lab":
        comparison(problem, statuses)
    elif page == "Scenario Lab":
        scenario_lab()
    else:
        research()


if __name__ == "__main__":
    main()
