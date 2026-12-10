"""AI Quiz Generator: Streamlit UI, validated generation, and SQLite persistence."""

from __future__ import annotations

import json
import os
import random
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator, Literal

import streamlit as st
from pydantic import BaseModel, Field, ValidationError, field_validator


DB_PATH = Path(__file__).with_name("quiz_app.db")


class MCQ(BaseModel):
    question: str = Field(min_length=8, max_length=500)
    options: dict[str, str]
    correct_option: Literal["A", "B", "C", "D"]
    explanation: str = Field(min_length=5, max_length=500)

    @field_validator("options")
    @classmethod
    def four_options(cls, value: dict[str, str]) -> dict[str, str]:
        if set(value) != {"A", "B", "C", "D"} or any(not x.strip() for x in value.values()):
            raise ValueError("Options must contain non-empty A, B, C, and D values.")
        return value


class QuizPayload(BaseModel):
    questions: list[MCQ]


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def initialize_db() -> None:
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS quizzes (
            quiz_id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL,
            topic TEXT NOT NULL,
            difficulty TEXT NOT NULL CHECK (difficulty IN ('Easy', 'Medium')),
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS questions (
            question_id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER NOT NULL REFERENCES quizzes(quiz_id) ON DELETE CASCADE,
            question_text TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_option TEXT NOT NULL CHECK (correct_option IN ('A', 'B', 'C', 'D')),
            explanation TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS attempts (
            attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER NOT NULL REFERENCES quizzes(quiz_id),
            student_name TEXT NOT NULL,
            answers_json TEXT NOT NULL,
            correct_count INTEGER NOT NULL,
            total_count INTEGER NOT NULL,
            percentage REAL NOT NULL,
            submitted_at TEXT NOT NULL
        );
        """)


def mock_quiz(subject: str, topic: str, count: int, difficulty: str) -> QuizPayload:
    """Clearly labelled deterministic mock bank for offline demonstrations."""
    templates = [
        (f"In {topic}, what is the main purpose of a foundational concept?", "To solve a defined problem", "To increase file size", "To remove all user input", "To replace every other concept", "A", "Foundational concepts are designed to solve a specific class of problems."),
        (f"Which practice is generally recommended when learning {topic}?", "Test small examples", "Skip validation", "Ignore error messages", "Use unexplained values", "A", "Small examples make behavior easier to understand and verify."),
        (f"What should you do when a {topic} operation returns an unexpected result?", "Inspect inputs and assumptions", "Repeat it without changes", "Delete the documentation", "Assume the result is correct", "A", "Checking inputs and assumptions is a reliable first debugging step."),
        (f"Which statement best describes a good {topic} solution?", "It is clear and fits the requirements", "It hides all behavior", "It avoids meaningful names", "It never handles errors", "A", "A useful solution is understandable and meets the stated requirements."),
        (f"Why are examples useful for {topic}?", "They show how an idea behaves", "They guarantee no bugs", "They replace practice", "They remove the need to reason", "A", "Examples connect an abstract idea to observable behavior."),
        (f"Which action improves confidence in a {topic} result?", "Verify it with a known case", "Change several things at once", "Ignore edge cases", "Avoid checking output", "A", "A known case provides a simple check that the result is plausible."),
        (f"What is a sensible first step before applying {topic}?", "Understand the input and goal", "Choose a random output", "Skip the problem statement", "Assume all data is valid", "A", "Understanding the input and goal helps choose an appropriate method."),
        (f"Which habit helps make {topic} work maintainable?", "Use descriptive names", "Duplicate logic everywhere", "Hide important assumptions", "Remove useful comments", "A", "Descriptive names help readers understand intent."),
        (f"How should invalid data for {topic} be handled?", "Validate it and report a clear error", "Silently accept it", "Return an unrelated result", "Crash without context", "A", "Validation and clear errors help users correct invalid input."),
        (f"What is the value of reviewing a {topic} answer?", "It can reveal mistakes and improve understanding", "It makes the answer longer", "It guarantees perfection", "It avoids learning", "A", "Reviewing helps identify errors and reinforces the underlying idea."),
    ]
    if difficulty == "Medium":
        templates = [(q.replace("what is the main purpose", "which option best explains the role"), a, b, c, d, key, exp) for q, a, b, c, d, key, exp in templates]
    selected = templates[:count]
    # Add subject context without pretending these generic prompts are subject-specific facts.
    questions = [MCQ(question=q.replace("In {topic}", f"In {subject} / {topic}"), options={"A": a, "B": b, "C": c, "D": d}, correct_option=key, explanation=exp) for q, a, b, c, d, key, exp in selected]
    return QuizPayload(questions=questions)


def generate_quiz(subject: str, topic: str, count: int, difficulty: str, mode: str) -> QuizPayload:
    if mode == "Mock mode (offline)":
        return mock_quiz(subject, topic, count, difficulty)
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is missing. Choose mock mode or configure the API key.")
    from openai import OpenAI

    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    prompt = f"Create exactly {count} original {difficulty} multiple-choice questions for undergraduate learners about {subject}: {topic}. Return JSON only in this schema: {{\"questions\":[{{\"question\":string,\"options\":{{\"A\":string,\"B\":string,\"C\":string,\"D\":string}},\"correct_option\":\"A|B|C|D\",\"explanation\":string}}]}}. Ensure one unambiguous correct answer and concise explanations."
    client = OpenAI(api_key=api_key, base_url=os.getenv("OPENAI_BASE_URL") or None)
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.5,
    )
    raw = response.choices[0].message.content or ""
    payload = QuizPayload.model_validate_json(raw)
    if len(payload.questions) != count:
        raise ValueError(f"The model returned {len(payload.questions)} questions; {count} were requested.")
    return payload


def save_quiz(subject: str, topic: str, difficulty: str, payload: QuizPayload) -> int:
    with connect() as db:
        cur = db.execute("INSERT INTO quizzes(subject, topic, difficulty, created_at) VALUES (?, ?, ?, ?)", (subject, topic, difficulty, datetime.now().astimezone().isoformat(timespec="seconds")))
        quiz_id = cur.lastrowid
        db.executemany(
            "INSERT INTO questions(quiz_id, question_text, option_a, option_b, option_c, option_d, correct_option, explanation) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [(quiz_id, q.question, q.options["A"], q.options["B"], q.options["C"], q.options["D"], q.correct_option, q.explanation) for q in payload.questions],
        )
    return int(quiz_id)


def load_quiz(quiz_id: int) -> tuple[sqlite3.Row | None, list[sqlite3.Row]]:
    with connect() as db:
        quiz = db.execute("SELECT * FROM quizzes WHERE quiz_id=?", (quiz_id,)).fetchone()
        questions = db.execute("SELECT * FROM questions WHERE quiz_id=? ORDER BY question_id", (quiz_id,)).fetchall()
    return quiz, questions


def save_attempt(quiz_id: int, name: str, answers: dict[str, str], correct: int, total: int) -> int:
    with connect() as db:
        cur = db.execute("INSERT INTO attempts(quiz_id, student_name, answers_json, correct_count, total_count, percentage, submitted_at) VALUES (?, ?, ?, ?, ?, ?, ?)", (quiz_id, name, json.dumps(answers), correct, total, round(correct / total * 100, 2), datetime.now().astimezone().isoformat(timespec="seconds")))
        return int(cur.lastrowid)


def show_review(attempt_id: int) -> None:
    with connect() as db:
        attempt = db.execute("SELECT a.*, q.subject, q.topic, q.difficulty FROM attempts a JOIN quizzes q ON q.quiz_id=a.quiz_id WHERE a.attempt_id=?", (attempt_id,)).fetchone()
        questions = db.execute("SELECT * FROM questions WHERE quiz_id=? ORDER BY question_id", (attempt["quiz_id"],)).fetchall() if attempt else []
    if not attempt:
        st.error("Attempt could not be found.")
        return
    answers = json.loads(attempt["answers_json"])
    st.subheader(f"Review · {attempt['subject']} / {attempt['topic']}")
    score_cols = st.columns(3)
    score_cols[0].metric("Score", f"{attempt['correct_count']} / {attempt['total_count']}", f"{attempt['percentage']:.0f}%")
    score_cols[1].metric("Correct", attempt["correct_count"])
    score_cols[2].metric("Incorrect", attempt["total_count"] - attempt["correct_count"])
    for index, q in enumerate(questions, 1):
        chosen = answers.get(str(q["question_id"]), "Unanswered")
        correct = q["correct_option"]
        st.markdown(f"**{index}. {q['question_text']}**")
        st.write(f"Your answer: {chosen} · Correct answer: {correct}")
        st.caption(q["explanation"])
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
    with connect() as db:
        quizzes = db.execute("SELECT q.quiz_id, q.subject, q.topic, q.difficulty, q.created_at, COUNT(x.question_id) AS question_count FROM quizzes q LEFT JOIN questions x ON x.quiz_id=q.quiz_id GROUP BY q.quiz_id ORDER BY q.quiz_id DESC").fetchall()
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
                with connect() as db:
                    attempt = db.execute("SELECT * FROM attempts WHERE attempt_id=?", (attempt_id,)).fetchone()
                if attempt and attempt["quiz_id"] == int(chosen_id):
                    st.success(f"Submitted: {attempt['correct_count']} / {attempt['total_count']} correct · {attempt['percentage']:.0f}%")
                    show_review(int(attempt_id))

with tab_history:
    st.subheader("Quiz history")
    with connect() as db:
        history = db.execute("SELECT a.attempt_id, a.student_name, a.correct_count, a.total_count, a.percentage, a.submitted_at, q.subject, q.topic, q.difficulty FROM attempts a JOIN quizzes q ON q.quiz_id=a.quiz_id ORDER BY a.attempt_id DESC LIMIT 100").fetchall()
    if not history:
        st.info("Attempts will appear here after a quiz is submitted.")
    else:
        st.dataframe([dict(r) for r in history], width="stretch", hide_index=True)
        review_id = st.selectbox("Select attempt to review", [r["attempt_id"] for r in history], format_func=lambda value: next(f"#{r['attempt_id']} · {r['student_name']} · {r['subject']} / {r['topic']} · {r['percentage']:.0f}%" for r in history if r["attempt_id"] == value))
        show_review(int(review_id))
