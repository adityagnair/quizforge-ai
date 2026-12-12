"""Interactive quiz-taking page."""

from __future__ import annotations

import streamlit as st

from backend.database import list_quizzes, load_attempt, load_quiz, save_attempt
from frontend.components import render_attempt_review, render_page_header


def question_label(question: dict, option: str) -> str:
    return f"{option}. {question['option_' + option.lower()]}"


def submit_quiz(quiz_id: int, questions: list[dict], student_name: str) -> int | None:
    name = student_name.strip()
    if not name:
        st.error("Enter a student name before submitting.", title="Name required")
        return None

    answers = {
        str(question["question_id"]): st.session_state.get(
            f"answer_{quiz_id}_{question['question_id']}"
        )
        for question in questions
    }
    correct = sum(
        answers[str(question["question_id"])] == question["correct_option"]
        for question in questions
    )
    return save_attempt(quiz_id, name, answers, correct, len(questions))


def render():
    render_page_header(
        "ACTIVE TRIAL / LIVE SESSION",
        "Enter the active trial",
        "Track your question nodes as you work, then save the completed trial for review.",
    )

    quizzes = list_quizzes()
    if not quizzes:
        st.info("No saved quizzes yet. Create one in Quiz Builder to get started.")
        return

    quiz_ids = [int(row["quiz_id"]) for row in quizzes]
    active_id = st.session_state.get("active_quiz_id")
    if (
        "session_quiz_picker" not in st.session_state
        or st.session_state["session_quiz_picker"] not in quiz_ids
    ):
        st.session_state["session_quiz_picker"] = (
            active_id if active_id in quiz_ids else quiz_ids[0]
        )
    quiz_labels = {
        int(row["quiz_id"]): (
            f"{row['subject']} · {row['topic']} · {row['difficulty']} · "
            f"{row['question_count']} questions"
        )
        for row in quizzes
    }
    selected_quiz_id = st.selectbox(
        "Choose a saved trial",
        quiz_ids,
        format_func=lambda value: quiz_labels[value],
        key="session_quiz_picker",
    )
    st.session_state["active_quiz_id"] = selected_quiz_id
    quiz, questions = load_quiz(int(selected_quiz_id))
    if not quiz or not questions:
        st.warning("This quiz does not contain any questions.")
        return

    meta_col, mode_col = st.columns([1.25, 0.75], vertical_alignment="bottom")
    with meta_col:
        st.subheader(quiz["subject"])
        st.caption(f"TRIAL // {quiz['topic'].upper()} · {len(questions)} NODES · {quiz['difficulty'].upper()}")
    with mode_col:
        view_mode = st.segmented_control(
            "Question display",
            ["One at a time", "All questions together"],
            default="One at a time",
            key="session_view_mode",
            width="stretch",
        )

    question_index_key = f"question_index_{selected_quiz_id}"
    st.session_state.setdefault(question_index_key, 0)
    question_index = min(
        max(int(st.session_state[question_index_key]), 0), len(questions) - 1
    )
    answer_keys = [
        f"answer_{selected_quiz_id}_{question['question_id']}" for question in questions
    ]
    answered_count = sum(bool(st.session_state.get(key)) for key in answer_keys)
    st.progress(
        answered_count / len(questions),
        text=f"TRIAL COMPLETION · {answered_count:02d} OF {len(questions):02d} ANSWERED",
    )
    question_col, map_col = st.columns([8, 4], gap="large")
    with question_col:
        if view_mode == "All questions together":
            for index, question in enumerate(questions, 1):
                with st.container(
                    border=True,
                    key=f"qf_card_session_question_{selected_quiz_id}_{question['question_id']}",
                ):
                    st.caption(f"TRIAL NODE {index:02d} / {len(questions):02d}")
                    st.markdown(f"### {question['question_text']}")
                    st.radio(
                        f"Answer for question {index}",
                        ["A", "B", "C", "D"],
                        index=None,
                        format_func=lambda option, row=question: question_label(row, option),
                        key=f"answer_{selected_quiz_id}_{question['question_id']}",
                        label_visibility="collapsed",
                    )
        else:
            st.caption(f"QUESTION {question_index + 1} OF {len(questions)}")
            question = questions[question_index]
            with st.container(
                border=True,
                key=f"qf_card_session_question_{selected_quiz_id}_{question['question_id']}",
            ):
                st.caption(f"TRIAL NODE {question_index + 1:02d} / {len(questions):02d}")
                st.markdown(f"### {question['question_text']}")
                st.radio(
                    "Answer options",
                    ["A", "B", "C", "D"],
                    index=None,
                    format_func=lambda option: question_label(question, option),
                    key=f"answer_{selected_quiz_id}_{question['question_id']}",
                    label_visibility="collapsed",
                )

            previous_col, next_col = st.columns(2)
            with previous_col:
                if st.button(
                    "Previous",
                    icon=":material/arrow_back:",
                    disabled=question_index == 0,
                    key=f"previous_{selected_quiz_id}",
                ):
                    st.session_state[question_index_key] = question_index - 1
                    st.rerun()
            with next_col:
                if st.button(
                    "Next question",
                    icon=":material/arrow_forward:",
                    disabled=question_index >= len(questions) - 1,
                    key=f"next_{selected_quiz_id}",
                ):
                    st.session_state[question_index_key] = question_index + 1
                    st.rerun()

    with map_col:
        with st.container(
            border=True,
            key=f"qf_card_session_map_{selected_quiz_id}",
        ):
            st.subheader("Forge map")
            st.caption(f"{answered_count} / {len(questions)} ANSWERED")
            for row_start in range(0, len(questions), 5):
                row_end = min(row_start + 5, len(questions))
                map_cols = st.columns(row_end - row_start, gap="small")
                for col_index, map_index in enumerate(range(row_start, row_end)):
                    question = questions[map_index]
                    is_answered = bool(st.session_state.get(answer_keys[map_index]))
                    map_icon = (
                        ":material/radio_button_checked:"
                        if map_index == question_index
                        else ":material/check_circle:"
                        if is_answered
                        else ":material/radio_button_unchecked:"
                    )
                    if map_cols[col_index].button(
                        f"{map_index + 1:02d}",
                        icon=map_icon,
                        key=f"forge_map_{selected_quiz_id}_{question['question_id']}",
                        width="stretch",
                    ):
                        st.session_state[question_index_key] = map_index
                        st.rerun()

            st.metric(
                "Remaining",
                len(questions) - answered_count,
                delta_color="off",
            )
            st.text_input(
                "Student name",
                placeholder="Enter a name to save this attempt",
                max_chars=60,
                key="session_student_name",
            )
            if st.button(
                "Submit trial",
                type="primary",
                icon=":material/check_circle:",
                key=f"submit_quiz_{selected_quiz_id}",
                width="stretch",
            ):
                attempt_id = submit_quiz(
                    int(selected_quiz_id),
                    questions,
                    st.session_state.get("session_student_name", ""),
                )
                if attempt_id is not None:
                    st.session_state["submitted_attempt_id"] = attempt_id

    attempt_id = st.session_state.get("submitted_attempt_id")
    attempt = load_attempt(int(attempt_id)) if attempt_id else None
    if attempt and attempt["quiz_id"] == int(selected_quiz_id):
        st.success(
            f"Submitted: {attempt['correct_count']} / {attempt['total_count']} correct · "
            f"{attempt['percentage']:.0f}%",
            title="Quiz submitted",
        )
        render_attempt_review(int(attempt_id), card_prefix="session")
