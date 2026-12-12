"""Saved attempts and explanation review page."""

import streamlit as st

from backend.database import list_attempt_history
from frontend.components import render_attempt_review


def render():
    history = list_attempt_history()
    if not history:
        st.info("Attempts will appear here after a quiz is submitted.")
        return

    needle = str(st.session_state.get("history_search", "")).strip().casefold()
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
    if not filtered:
        st.info("No attempts match that search.")
        st.text_input(
            "Search attempts",
            type="search",
            placeholder="Filter by student, subject, or topic...",
            key="history_search",
        )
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
    attempt_ids = [int(row["attempt_id"]) for row in filtered]
    labels = {
        int(row["attempt_id"]): (
            f"#{row['attempt_id']} · {row['student_name']} · "
            f"{row['subject']} / {row['topic']} · {row['percentage']:.0f}%"
        )
        for row in filtered
    }

    selected_attempt_id = st.session_state.get("history_attempt_picker")
    if selected_attempt_id not in attempt_ids:
        selected_attempt_id = attempt_ids[0]
        st.session_state["history_attempt_picker"] = selected_attempt_id
    selected_row = next(row for row in filtered if int(row["attempt_id"]) == int(selected_attempt_id))
    average_score = sum(float(row["percentage"]) for row in history) / len(history)
    best_score = max(float(row["percentage"]) for row in history)

    with st.container(border=True, key="qf_card_history_summary"):
        st.caption("TRIAL SUMMARY")
        summary_cols = st.columns(4)
        summary_cols[0].metric(
            "Score",
            f"{selected_row['correct_count']} / {selected_row['total_count']}",
            f"{selected_row['percentage']:.0f}%",
        )
        summary_cols[1].metric("Saved attempts", len(history))
        summary_cols[2].metric("Average score", f"{average_score:.0f}%")
        summary_cols[3].metric("Best score", f"{best_score:.0f}%")
        st.caption("AUTO-SAVED TO SQLITE")

    history_col, review_col = st.columns([5, 7], gap="large")
    with history_col:
        with st.container(border=True, key="qf_card_history_list"):
            st.subheader("Saved SQLite attempts")
            st.text_input(
                "Search attempts",
                type="search",
                placeholder="Filter by student, subject, or topic...",
                key="history_search",
            )
            st.dataframe(
                display_rows,
                width="stretch",
                hide_index=True,
                alt="Saved trial attempts with learners, topics, scores, and submission times",
            )
            selected_attempt_id = st.selectbox(
                "Select a trial to review",
                attempt_ids,
                format_func=lambda value: labels[value],
                key="history_attempt_picker",
            )
    with review_col:
        with st.container(border=True, key="qf_card_history_detail"):
            st.subheader("Trial debrief")
            render_attempt_review(int(selected_attempt_id), card_prefix="history")
