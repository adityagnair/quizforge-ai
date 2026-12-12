"""Score summary and explanation review for submitted attempts."""

import streamlit as st

from backend.database import list_attempt_history
from frontend.components import render_attempt_review, render_page_header


def render():
    render_page_header(
        "FORGE / TRIAL DEBRIEF",
        "Results & review",
        "Inspect a submitted score, compare answers, and revisit every explanation.",
    )

    attempts = list_attempt_history()
    if not attempts:
        st.info("Submit a quiz to see its score and answer review here.")
        return

    attempt_ids = [int(row["attempt_id"]) for row in attempts]
    preferred_id = st.session_state.get("submitted_attempt_id")
    default_index = attempt_ids.index(preferred_id) if preferred_id in attempt_ids else 0
    labels = {
        int(row["attempt_id"]): (
            f"#{row['attempt_id']} · {row['student_name']} · "
            f"{row['subject']} / {row['topic']} · {row['percentage']:.0f}%"
        )
        for row in attempts
    }
    attempt_id = st.selectbox(
        "Choose a submitted attempt",
        attempt_ids,
        index=default_index,
        format_func=lambda value: labels[value],
        key="results_attempt_picker",
    )
    with st.container(border=True, key="qf_card_results_review"):
        render_attempt_review(int(attempt_id), card_prefix="results")
