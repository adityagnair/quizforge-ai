"""Dashboard overview and recent activity."""

import streamlit as st

from backend.database import get_dashboard_stats
from frontend.components import render_page_header


def render():
    render_page_header(
        "FORGE / OPERATIONS",
        "Learning dashboard",
        "A live snapshot of forged quizzes, generated questions, and learner activity.",
    )

    stats = get_dashboard_stats()
    metrics = st.columns(4)
    metrics[0].metric("Quizzes", stats["quiz_count"])
    metrics[1].metric("Questions", stats["question_count"])
    metrics[2].metric("Attempts", stats["attempt_count"])
    metrics[3].metric("Average score", f"{stats['average_score']:.0f}%")

    st.subheader("Recent forged trials")
    recent = stats["recent_attempts"]
    if recent:
        st.dataframe(
            [
                {
                    "Learner": row["student_name"],
                    "Subject": row["subject"],
                    "Topic": row["topic"],
                    "Difficulty": row["difficulty"],
                    "Score": f"{row['correct_count']} / {row['total_count']} ({row['percentage']:.0f}%)",
                    "Submitted": row["submitted_at"],
                }
                for row in recent
            ],
            width="stretch",
            hide_index=True,
            alt="Five most recent quiz attempts and scores",
        )
    else:
        st.info("No attempts have been submitted yet. Create a quiz, then take it to see activity here.")

    st.caption("Use the Quiz Builder tab to create your next quiz.")
