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
            "frontend/app_pages/quiz_builder.py",
            title="Quiz Builder",
            icon=":material/tune:",
            url_path="builder",
            help="Create and validate a multiple-choice quiz. Choose a subject, topic, difficulty, and question source.",
        ),
        st.Page(
            "frontend/app_pages/quiz_session.py",
            title="Quiz Session",
            icon=":material/quiz:",
            url_path="session",
            help="Take a saved quiz one question at a time or as a full list, then submit it for scoring.",
        ),
        st.Page(
            "frontend/app_pages/history_review.py",
            title="History & Review",
            icon=":material/history:",
            url_path="history",
            help="Search saved quiz attempts, compare scores, and review correct answers and explanations.",
        ),
    ],
    position="sidebar",
)
page.run()
