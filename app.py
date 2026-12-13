"""Single-page Streamlit entry point for QuizForge AI."""

import os

import streamlit as st

from backend import sample_data
from backend.database import get_dashboard_stats, initialize_db
from frontend import components
from frontend.app_pages import dashboard, history_review, quiz_builder, quiz_session, results


st.set_page_config(page_title="QuizForge AI", page_icon="⚡", layout="wide")
components.inject_global_styles()
initialize_db()

stats = get_dashboard_stats()
if (
    os.environ.get("QUIZ_SEED_SAMPLES", "1") == "1"
    and stats["quiz_count"] == 0
    and stats["attempt_count"] == 0
):
    sample_data.main()
    stats = get_dashboard_stats()

st.markdown(
    '<header class="qf-appbar">'
    '<div class="qf-brand"><div class="qf-brand-mark">'
    '<span class="material-symbols-outlined">local_fire_department</span></div>'
    '<div><div class="qf-brand-name">QUIZ FORGE</div>'
    '<div class="qf-brand-sub">AI ENGINE · PYDANTIC + SQLITE</div></div></div>'
    '<div class="qf-appbar-status"><span class="qf-status-led"></span>'
    f'<span>FORGE ONLINE · {stats["attempt_count"]} SAVED TRIALS</span></div>'
    '</header>',
    unsafe_allow_html=True,
)

dashboard_tab, builder_tab, session_tab, results_tab, history_tab = st.tabs(
    [
        ":material/dashboard: Dashboard",
        ":material/local_fire_department: Forge quiz",
        ":material/bolt: Active trial",
        ":material/analytics: Results",
        ":material/inventory_2: Archive & history",
    ]
)
with dashboard_tab:
    dashboard.render()
with builder_tab:
    quiz_builder.render()
with session_tab:
    quiz_session.render()
with results_tab:
    results.render()
with history_tab:
    history_review.render()
