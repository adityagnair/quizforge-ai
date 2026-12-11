"""Shared presentation helpers for QuizForge pages."""

import json

import streamlit as st

from backend.database import load_attempt_review


def render_page_header(eyebrow: str, title: str, description: str) -> None:
    st.caption(eyebrow)
    st.title(title)
    st.caption(description)


def render_attempt_review(attempt_id: int) -> None:
    attempt, questions = load_attempt_review(attempt_id)
    if not attempt:
        st.error("Attempt could not be found.")
        return

    answers = json.loads(attempt["answers_json"])
    st.subheader(f"{attempt['subject']} · {attempt['topic']}")
    score_cols = st.columns(3)
    score_cols[0].metric(
        "Score",
        f"{attempt['correct_count']} / {attempt['total_count']}",
        f"{attempt['percentage']:.0f}%",
    )
    score_cols[1].metric("Correct", attempt["correct_count"])
    score_cols[2].metric(
        "Incorrect", attempt["total_count"] - attempt["correct_count"]
    )

    for index, question in enumerate(questions, 1):
        chosen = answers.get(str(question["question_id"])) or "Unanswered"
        correct = question["correct_option"]
        with st.container(border=True):
            st.markdown(f"**{index}. {question['question_text']}**")
            st.write(f"Your answer: {chosen} · Correct answer: {correct}")
            st.caption(question["explanation"])
