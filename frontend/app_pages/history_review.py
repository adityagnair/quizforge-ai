"""Saved attempts and explanation review page."""

import streamlit as st

from backend.database import list_attempt_history
from frontend.components import render_attempt_review, render_page_header


def render():
    render_page_header(
        "QUIZFORGE / HISTORY",
        "Saved attempts & explanations",
        "Search persisted quiz attempts, compare scores, and review each selected answer.",
    )

    history = list_attempt_history()
    if not history:
        st.info("Attempts will appear here after a quiz is submitted.")
        return

    search = st.text_input(
        "Search attempts",
        type="search",
        placeholder="Filter by student, subject, or topic...",
        key="history_search",
    )
    needle = search.strip().casefold()
    filtered = [
        attempt
        for attempt in history
        if not needle
        or needle
        in " ".join(
            str(attempt[field])
            for field in ("student_name", "subject", "topic", "difficulty")
        ).casefold()
    ]

    total_attempts = len(history)
    average_score = sum(float(row["percentage"]) for row in history) / total_attempts
    best_score = max(float(row["percentage"]) for row in history)
    metric_cols = st.columns(3)
    metric_cols[0].metric("Saved attempts", total_attempts)
    metric_cols[1].metric("Average score", f"{average_score:.0f}%")
    metric_cols[2].metric("Best score", f"{best_score:.0f}%")

    st.subheader("SQLite attempts")
    if not filtered:
        st.info("No attempts match that search.")
        return

    display_rows = [
        {
            "Attempt": f"#{row['attempt_id']}",
            "Student": row["student_name"],
            "Subject": row["subject"],
            "Topic": row["topic"],
            "Level": row["difficulty"],
            "Score": f"{row['correct_count']} / {row['total_count']} ({row['percentage']:.0f}%)",
            "Submitted": row["submitted_at"],
        }
        for row in filtered
    ]
    st.dataframe(
        display_rows,
        width="stretch",
        hide_index=True,
        alt="Saved quiz attempts with student names, subjects, scores, and submission times",
    )

    attempt_ids = [int(row["attempt_id"]) for row in filtered]
    labels = {
        int(row["attempt_id"]): (
            f"#{row['attempt_id']} · {row['student_name']} · "
            f"{row['subject']} / {row['topic']} · {row['percentage']:.0f}%"
        )
        for row in filtered
    }
    selected_attempt_id = st.selectbox(
        "Select an attempt to review",
        attempt_ids,
        format_func=lambda value: labels[value],
        key="history_attempt_picker",
    )
    with st.container(border=True):
        st.subheader("Attempt review")
        render_attempt_review(int(selected_attempt_id))
