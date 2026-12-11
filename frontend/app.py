"""Streamlit user interface for the QuizForge application."""

from __future__ import annotations

import json

import streamlit as st
from pydantic import ValidationError

from backend.database import (
    initialize_db,
    list_attempt_history,
    list_quizzes,
    load_attempt,
    load_attempt_review,
    load_quiz,
    save_attempt,
    save_quiz,
)
from backend.quiz_service import generate_quiz


def show_review(attempt_id: int) -> None:
    attempt, questions = load_attempt_review(attempt_id)
    if not attempt:
        st.error("Attempt could not be found.")
        return
    answers = json.loads(attempt["answers_json"])
    st.subheader(f"Review · {attempt['subject']} / {attempt['topic']}")
    score_cols = st.columns(3)
    score_cols[0].metric("Score", f"{attempt['correct_count']} / {attempt['total_count']}", f"{attempt['percentage']:.0f}%")
    score_cols[1].metric("Correct", attempt["correct_count"])
    score_cols[2].metric("Incorrect", attempt["total_count"] - attempt["correct_count"])
    for index, question in enumerate(questions, 1):
        chosen = answers.get(str(question["question_id"]), "Unanswered")
        correct = question["correct_option"]
        st.markdown(f"**{index}. {question['question_text']}**")
        st.write(f"Your answer: {chosen} · Correct answer: {correct}")
        st.caption(question["explanation"])
        st.divider()


st.set_page_config(page_title="QuizForge AI", page_icon="Q", layout="wide")
st.markdown("""<style>
:root { --qf-cyan:#06b6d4; --qf-teal:#14b8a6; --qf-green:#10b981; --qf-panel:#0a0a0a; --qf-border:#262626; }
.stApp { color:#f1f5f9; background:radial-gradient(ellipse at 12% 0%,rgba(6,182,212,.10),transparent 30rem),radial-gradient(ellipse at 92% 24%,rgba(16,185,129,.07),transparent 32rem),#000; }
[data-testid="stHeader"] { background:rgba(0,0,0,.88); border-bottom:1px solid #202020; }
.block-container {max-width:1100px; padding-top:4.25rem; padding-bottom:3rem}
.brandbar {display:flex; align-items:center; justify-content:space-between; gap:1rem; padding:.15rem 0 1.2rem; border-bottom:1px solid #202020; margin-bottom:2.2rem}
.brandlockup {display:flex; align-items:center; gap:.8rem}
.brandmark {display:grid; place-items:center; width:42px; height:42px; border-radius:14px; color:#001316; font-size:21px; font-weight:800; background:linear-gradient(135deg,#22d3ee,#14b8a6,#34d399); box-shadow:0 8px 28px rgba(6,182,212,.18)}
.brandname {display:flex; align-items:center; gap:.55rem; color:#f8fafc; font-size:1.18rem; font-weight:750; letter-spacing:-.025em}
.brandbadge {padding:.18rem .5rem; border:1px solid rgba(6,182,212,.35); border-radius:999px; background:rgba(6,182,212,.09); color:#67e8f9; font:600 .62rem ui-monospace,monospace; letter-spacing:.09em; text-transform:uppercase}
.brandsub {margin-top:.12rem; color:#a3a3a3; font-size:.72rem}
.brandmeta {padding:.45rem .7rem; border:1px solid #262626; border-radius:999px; color:#a3a3a3; font:500 .69rem ui-monospace,monospace}
.hero {max-width:760px; margin:0 auto 2rem; text-align:center}
.hero-kicker {display:inline-flex; align-items:center; gap:.5rem; padding:.38rem .72rem; border:1px solid rgba(6,182,212,.28); border-radius:999px; background:rgba(6,182,212,.08); color:#67e8f9; font-size:.72rem; font-weight:600}
.hero-dot {width:7px; height:7px; border-radius:50%; background:#22d3ee; box-shadow:0 0 12px #06b6d4}
.hero h1 {margin:.95rem 0 .55rem; color:#f8fafc; font-size:clamp(2rem,4vw,3.15rem); font-weight:800; letter-spacing:-.045em; line-height:1.12}
.hero h1 span {background:linear-gradient(90deg,#f8fafc,#67e8f9,#a7f3d0); -webkit-background-clip:text; background-clip:text; color:transparent}
.hero p {margin:0 auto; max-width:650px; color:#a3a3a3; font-size:.93rem; line-height:1.65}
[data-baseweb="tab-list"] {gap:.5rem; padding:.35rem; background:#090909; border:1px solid #262626; border-radius:15px; width:max-content; max-width:100%; margin:0 auto 1.4rem}
[data-baseweb="tab"] {height:40px; padding:0 1rem; border-radius:10px; color:#a3a3a3; font-weight:600}
[data-baseweb="tab"][aria-selected="true"] {background:#171717; color:#67e8f9; box-shadow:0 1px 4px rgba(0,0,0,.55)}
[data-testid="stVerticalBlockBorderWrapper"] {background:rgba(10,10,10,.88); border-color:#262626; border-radius:22px; box-shadow:0 18px 55px rgba(0,0,0,.28)}
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input {background:#111; color:#f8fafc; border-color:#303030; min-height:46px}
[data-baseweb="select"] > div {background:#111; color:#f8fafc; border-color:#303030; min-height:44px}
[data-testid="stRadio"] label, [data-testid="stRadio"] label p {color:#e5e7eb !important}
[data-testid="stRadio"] [role="radiogroup"] {gap:.55rem}
[data-testid="stRadio"] [role="radiogroup"] > label {min-height:42px; padding:.55rem .75rem; border:1px solid #292929; border-radius:11px; background:#101010; transition:border-color .16s,background .16s}
[data-testid="stRadio"] [role="radiogroup"] > label:hover {border-color:rgba(6,182,212,.55); background:#11191a}
[data-testid="stMetric"] {background:#0a0a0a; border:1px solid #262626; padding:1rem; border-radius:14px}
.stButton > button, [data-testid="stFormSubmitButton"] button {min-height:44px; border-radius:11px; font-weight:650; border-color:#303030}
.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] button[kind="primary"] {background:linear-gradient(100deg,#06b6d4,#14b8a6,#10b981); color:#001316; border:0; box-shadow:0 8px 24px rgba(6,182,212,.15)}
[data-testid="stExpander"] {border-color:#282828; border-radius:14px; background:#090909}
[data-testid="stDataFrame"] {border:1px solid #262626; border-radius:12px; overflow:hidden}
@media (max-width:640px) { .brandmeta {display:none} [data-baseweb="tab-list"] {width:100%; justify-content:center} [data-baseweb="tab"] {padding:0 .65rem; font-size:.82rem} }
</style>""", unsafe_allow_html=True)
initialize_db()

st.markdown("""<div class="brandbar">
  <div class="brandlockup"><div class="brandmark">Q</div><div>
    <div class="brandname">QuizForge <span class="brandbadge">AI Studio</span></div>
    <div class="brandsub">Structured MCQ Engine &amp; SQLite Persistence</div>
  </div></div>
  <div class="brandmeta">PYDANTIC VALIDATION &nbsp;·&nbsp; SQLITE</div>
</div>
<section class="hero">
  <div class="hero-kicker"><span class="hero-dot"></span> Structured assessment studio</div>
  <h1><span>Craft validated assessments in seconds</span></h1>
  <p>Set a subject, topic, difficulty, and question count. Review each answer and explanation after submission.</p>
</section>""", unsafe_allow_html=True)
tab_create, tab_take, tab_history = st.tabs(["Generate", "Active Quiz", "History"])

with tab_create:
    with st.container(border=True):
        st.subheader("Configure your quiz")
        st.caption("Create a schema-checked set of multiple-choice questions for classroom revision.")
        subject_col, topic_col = st.columns(2)
        with subject_col:
            subject = st.text_input("Subject", placeholder="e.g., Python basics", max_chars=80)
        with topic_col:
            topic = st.text_input("Specific topic", placeholder="e.g., Loops and iteration", max_chars=100)
        settings_left, settings_mid, settings_right = st.columns([1, 1, 1.35])
        with settings_left:
            difficulty = st.selectbox("Difficulty level", ["Easy", "Medium"])
        with settings_mid:
            count = st.number_input("Questions", min_value=5, max_value=10, value=5, step=1)
        with settings_right:
            mode = st.radio("Question source", ["Mock mode (offline)", "AI mode (API key required)"], help="Mock mode is clearly labelled sample content and works without network access.")
        if mode.startswith("AI"):
            st.caption("Configure OPENAI_API_KEY, with optional OPENAI_MODEL and OPENAI_BASE_URL, in your environment.")
        if st.button("Generate structured quiz", type="primary", width="stretch"):
            clean_subject, clean_topic = subject.strip(), topic.strip()
            if not clean_subject or not clean_topic:
                st.error("Enter both a subject and a topic.")
            else:
                try:
                    result = generate_quiz(clean_subject, clean_topic, int(count), difficulty, mode)
                    if len(result.questions) != int(count):
                        raise ValueError("Question count did not match the request.")
                    quiz_id = save_quiz(clean_subject, clean_topic, difficulty, result)
                    st.session_state.active_quiz_id = quiz_id
                    st.session_state.pop("submitted_attempt_id", None)
                    st.success(f"Created quiz #{quiz_id} with {len(result.questions)} validated questions. Open Active Quiz to begin.")
                    with st.expander("Preview structured question"):
                        st.json(result.questions[0].model_dump())
                except (RuntimeError, ValueError, ValidationError) as exc:
                    st.error(f"Could not generate a valid quiz: {exc}")
                except Exception as exc:
                    st.error(f"Quiz generation failed: {exc}")

with tab_take:
    st.subheader("Active quiz")
    quizzes = list_quizzes()
    if not quizzes:
        st.info("No quizzes yet. Create one first.")
    else:
        labels = {r["quiz_id"]: f"#{r['quiz_id']} · {r['subject']} / {r['topic']} · {r['difficulty']} · {r['question_count']} questions" for r in quizzes}
        default_index = next((i for i, r in enumerate(quizzes) if r["quiz_id"] == st.session_state.get("active_quiz_id")), 0)
        chosen_id = st.selectbox("Choose a quiz", list(labels), index=default_index, format_func=lambda value: labels[value])
        quiz, questions = load_quiz(int(chosen_id))
        if quiz and questions:
            with st.form(f"quiz_form_{chosen_id}"):
                student_name = st.text_input("Student name (sample or fictional data)", max_chars=60, placeholder="e.g., Alex")
                answers: dict[str, str] = {}
                for i, q in enumerate(questions, 1):
                    st.markdown(f"**{i}. {q['question_text']}**")
                    answers[str(q["question_id"])] = st.radio(f"Answer {i}", ["A", "B", "C", "D"], index=None, format_func=lambda key, row=q: f"{key}. {row['option_' + key.lower()]}", key=f"answer_v2_{chosen_id}_{q['question_id']}", label_visibility="collapsed")
                submitted = st.form_submit_button("Submit answers", type="primary", width="stretch")
            if submitted:
                name = student_name.strip()
                if not name:
                    st.error("Enter a student name to save this attempt.")
                else:
                    correct = sum(answers[str(q["question_id"])] == q["correct_option"] for q in questions)
                    attempt_id = save_attempt(int(chosen_id), name, answers, correct, len(questions))
                    st.session_state.submitted_attempt_id = attempt_id
            attempt_id = st.session_state.get("submitted_attempt_id")
            if attempt_id:
                attempt = load_attempt(int(attempt_id))
                if attempt and attempt["quiz_id"] == int(chosen_id):
                    st.success(f"Submitted: {attempt['correct_count']} / {attempt['total_count']} correct · {attempt['percentage']:.0f}%")
                    show_review(int(attempt_id))

with tab_history:
    st.subheader("Quiz history")
    history = list_attempt_history()
    if not history:
        st.info("Attempts will appear here after a quiz is submitted.")
    else:
        st.dataframe(
            history,
            width="stretch",
            hide_index=True,
            alt="Saved quiz attempts with student names, topics, scores, and submission times",
        )
        review_id = st.selectbox("Select attempt to review", [r["attempt_id"] for r in history], format_func=lambda value: next(f"#{r['attempt_id']} · {r['student_name']} · {r['subject']} / {r['topic']} · {r['percentage']:.0f}%" for r in history if r["attempt_id"] == value))
        show_review(int(review_id))
