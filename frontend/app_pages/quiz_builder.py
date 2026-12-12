"""Quiz creation and structured-output preview page."""

from __future__ import annotations

import json

import streamlit as st
from pydantic import ValidationError

from backend.database import list_attempt_history, save_quiz
from backend.models import QuizPayload
from backend.quiz_service import generate_quiz


SUBJECTS = [
    "Python basics",
    "SQL fundamentals",
    "Data Structures",
    "Operating Systems",
    "LLM Fundamentals",
]
TOPICS_BY_SUBJECT = {
    "Python basics": [
        "Variables and data types",
        "Control flow and loops",
        "Functions",
        "Lists and dictionaries",
        "Exceptions",
    ],
    "SQL fundamentals": [
        "SELECT and filtering",
        "Joins",
        "Aggregation and GROUP BY",
        "Keys and constraints",
        "Transactions and ACID",
    ],
    "Data Structures": [
        "Arrays and linked lists",
        "Stacks and queues",
        "Trees and traversals",
        "Hash tables",
        "Graph algorithms",
    ],
    "Operating Systems": [
        "Processes and threads",
        "CPU scheduling",
        "Memory management",
        "Synchronization",
        "Deadlocks",
    ],
    "LLM Fundamentals": [
        "Tokens and embeddings",
        "Transformer architecture",
        "Prompt engineering",
        "Retrieval-augmented generation",
        "Model evaluation",
    ],
}
DEFAULT_TOPICS = [
    "Foundational concepts",
    "Core terminology",
    "Practical applications",
    "Common operations",
]


def render():
    left, right = st.columns([7, 5], gap="large")
    with left:
        with st.container(border=True, key="qf_card_builder_config"):
            st.caption("GENERATION BAY · PYDANTIC v2")
            st.subheader("Forge technical trial")
            st.caption(
                "Synthesize validated questions with explanations and save each trial to SQLite."
            )
            preset = st.pills(
                "Quick-fill forge presets",
                list(TOPICS_BY_SUBJECT),
                selection_mode="single",
                key="builder_preset",
            )
            if preset and preset != st.session_state.get("builder_applied_preset"):
                st.session_state["builder_subject"] = preset
                st.session_state["builder_topic"] = TOPICS_BY_SUBJECT[preset][0]
                st.session_state["builder_applied_preset"] = preset

            subject = st.selectbox(
                "Subject",
                SUBJECTS,
                index=None,
                accept_new_options=True,
                placeholder="Choose a subject or enter your own",
                key="builder_subject",
            )
            topic_options = TOPICS_BY_SUBJECT.get(subject, DEFAULT_TOPICS)
            with st.form("quiz_builder_form"):
                topic = st.selectbox(
                    "Topic",
                    topic_options,
                    index=None,
                    accept_new_options=True,
                    placeholder="Choose a topic or enter your own",
                    help="Topic suggestions update with the selected subject. You can also type a custom topic.",
                    key="builder_topic",
                )
                difficulty = st.segmented_control(
                    "Difficulty",
                    ["Easy", "Medium"],
                    default="Medium",
                    key="builder_difficulty",
                    width="stretch",
                )
                count = st.segmented_control(
                    "Question count (5–10)",
                    [5, 6, 7, 8, 9, 10],
                    default=5,
                    key="builder_count",
                    width="stretch",
                )
                mode = st.selectbox(
                    "Question source",
                    ["Mock mode (offline)", "AI mode (API key required)"],
                    key="builder_source",
                )
                if mode.startswith("AI"):
                    st.caption("AI mode reads OPENAI_API_KEY and optional model settings from the environment.")
                submitted = st.form_submit_button(
                    "FORGE QUIZ",
                    type="primary",
                    icon=":material/local_fire_department:",
                    width="stretch",
                    key="generate_quiz",
                )

        generation_error = None
        if submitted:
            clean_subject = str(subject or "").strip()
            clean_topic = str(topic or "").strip()
            if not clean_subject or not clean_topic:
                generation_error = "Enter both a subject and a topic."
            else:
                try:
                    payload = generate_quiz(
                        clean_subject, clean_topic, int(count), str(difficulty), mode
                    )
                    if len(payload.questions) != int(count):
                        raise ValueError("Question count did not match the request.")
                    quiz_id = save_quiz(clean_subject, clean_topic, str(difficulty), payload)
                    st.session_state["active_quiz_id"] = quiz_id
                    st.session_state["session_quiz_picker"] = quiz_id
                    st.session_state.pop("submitted_attempt_id", None)
                    st.session_state["quiz_preview"] = payload.model_dump()
                    st.session_state["quiz_preview_subject"] = clean_subject
                    st.session_state["quiz_preview_topic"] = clean_topic
                    st.session_state["quiz_preview_id"] = quiz_id
                except (RuntimeError, ValueError, ValidationError) as exc:
                    generation_error = str(exc)
                except Exception as exc:
                    generation_error = f"Quiz generation failed: {exc}"

        if generation_error:
            st.error(generation_error, title="Could not generate quiz")
        elif submitted:
            st.success(
                f"Quiz #{st.session_state['quiz_preview_id']} saved with {len(st.session_state['quiz_preview']['questions'])} validated questions."
            )

    with right:
        with st.container(border=True, key="qf_card_builder_output"):
            st.subheader("Recent forged trials")
            recent_attempts = list_attempt_history(limit=3)
            if recent_attempts:
                for attempt in recent_attempts:
                    with st.container(
                        border=True,
                        key=f"qf_card_builder_recent_{attempt['attempt_id']}",
                    ):
                        trial_col, score_col = st.columns([4, 1], vertical_alignment="center")
                        trial_col.markdown(f"**{attempt['subject']} · {attempt['topic']}**")
                        trial_col.caption(
                            f"{attempt['student_name']} · {attempt['difficulty']} · "
                            f"{attempt['submitted_at']}"
                        )
                        score_col.metric(
                            "Score",
                            f"{attempt['correct_count']} / {attempt['total_count']}",
                            f"{attempt['percentage']:.0f}%",
                        )
            else:
                st.caption("Completed trials will appear here after submission.")

            st.subheader("Pydantic output contract")
            preview = st.session_state.get("quiz_preview")
            if preview:
                st.caption(
                    f"Quiz #{st.session_state.get('quiz_preview_id')} · "
                    f"{st.session_state.get('quiz_preview_subject')} / "
                    f"{st.session_state.get('quiz_preview_topic')}"
                )
                output_tab, schema_tab = st.tabs(["JSON output", "Pydantic schema"])
                with output_tab:
                    st.code(json.dumps(preview, indent=2, ensure_ascii=False), language="json")
                with schema_tab:
                    st.json(QuizPayload.model_json_schema())
                st.caption("Your quiz is ready. Select the Quiz Session tab to start.")
            else:
                st.info("Your validated questions will appear here after generation.")
                st.caption("Each question includes four options, one correct answer, and a short explanation.")
