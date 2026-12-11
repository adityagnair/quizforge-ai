"""Single-page Streamlit entry point for QuizForge AI."""

import streamlit as st

from backend.database import get_dashboard_stats, initialize_db
from frontend import components
from frontend.app_pages import dashboard, history_review, quiz_builder, quiz_session, results


st.set_page_config(page_title="QuizForge AI", page_icon="⚡", layout="wide")
components.inject_global_styles()
initialize_db()

with st.sidebar:
    st.markdown(
        '<div class="qf-brand"><div class="qf-brand-mark">'
        '<span class="material-symbols-outlined">bolt</span></div>'
        '<div><div class="qf-brand-name">QuizForge</div>'
        '<div class="qf-brand-sub">Pydantic + SQLite</div></div></div>',
        unsafe_allow_html=True,
    )
    st.caption("Quiz workspace")
    st.divider()
    stats = get_dashboard_stats()
    st.markdown(
        '<div class="qf-side-status"><div class="qf-side-status-top">'
        '<span>quiz_app.db</span><span>SQLITE3</span></div>'
        f'<div class="qf-side-status-bottom">{stats["attempt_count"]} saved attempts</div></div>',
        unsafe_allow_html=True,
    )

dashboard_tab, builder_tab, session_tab, results_tab, history_tab = st.tabs(
    ["Dashboard", "Quiz Builder", "Quiz Session", "Results", "History & Review"]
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
