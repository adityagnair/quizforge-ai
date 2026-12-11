"""Streamlit entry point and shared navigation for QuizForge AI."""

import streamlit as st

from backend.database import initialize_db


st.set_page_config(page_title="QuizForge AI", page_icon="Q", layout="wide")
initialize_db()

with st.sidebar:
    st.title("QuizForge")
    st.caption("AI assessment studio")
    st.divider()
    st.caption("Build a quiz, take a session, or review saved attempts.")

page = st.navigation(
    [
        st.Page(
            "frontend/app_pages/dashboard.py",
            title="Dashboard",
            icon=":material/dashboard:",
            url_path="dashboard",
            default=False,
        ),
        st.Page(
            "frontend/app_pages/quiz_builder.py",
            title="Quiz Builder",
            icon=":material/tune:",
            url_path="builder",
            default=True,
        ),
        st.Page(
            "frontend/app_pages/quiz_session.py",
            title="Quiz Session",
            icon=":material/quiz:",
            url_path="session",
        ),
        st.Page(
            "frontend/app_pages/results.py",
            title="Results",
            icon=":material/assessment:",
            url_path="results",
        ),
        st.Page(
            "frontend/app_pages/history_review.py",
            title="History & Review",
            icon=":material/history:",
            url_path="history",
        ),
    ],
    position="sidebar",
)
page.run()
