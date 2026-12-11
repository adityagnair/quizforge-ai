"""SQLite persistence for quizzes and student attempts."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator

from .models import QuizPayload


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.environ.get("QUIZ_DB_PATH", str(PROJECT_ROOT / "quiz_app.db")))


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    db_path = Path(os.environ.get("QUIZ_DB_PATH", str(DB_PATH)))
    conn = sqlite3.connect(db_path)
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


def save_quiz(subject: str, topic: str, difficulty: str, payload: QuizPayload) -> int:
    with connect() as db:
        cur = db.execute("INSERT INTO quizzes(subject, topic, difficulty, created_at) VALUES (?, ?, ?, ?)", (subject, topic, difficulty, datetime.now().astimezone().isoformat(timespec="seconds")))
        quiz_id = cur.lastrowid
        db.executemany(
            "INSERT INTO questions(quiz_id, question_text, option_a, option_b, option_c, option_d, correct_option, explanation) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [(quiz_id, q.question, q.options["A"], q.options["B"], q.options["C"], q.options["D"], q.correct_option, q.explanation) for q in payload.questions],
        )
    return int(quiz_id)


def load_quiz(quiz_id: int) -> tuple[dict | None, list[dict]]:
    with connect() as db:
        quiz = db.execute("SELECT * FROM quizzes WHERE quiz_id=?", (quiz_id,)).fetchone()
        questions = db.execute("SELECT * FROM questions WHERE quiz_id=? ORDER BY question_id", (quiz_id,)).fetchall()
    return (dict(quiz) if quiz else None), [dict(question) for question in questions]


def save_attempt(quiz_id: int, name: str, answers: dict[str, str | None], correct: int, total: int) -> int:
    with connect() as db:
        cur = db.execute("INSERT INTO attempts(quiz_id, student_name, answers_json, correct_count, total_count, percentage, submitted_at) VALUES (?, ?, ?, ?, ?, ?, ?)", (quiz_id, name, json.dumps(answers), correct, total, round(correct / total * 100, 2), datetime.now().astimezone().isoformat(timespec="seconds")))
        return int(cur.lastrowid)



def list_quizzes() -> list[dict]:
    with connect() as db:
        rows = db.execute(
            """SELECT q.quiz_id, q.subject, q.topic, q.difficulty, q.created_at,
                      COUNT(x.question_id) AS question_count
               FROM quizzes q LEFT JOIN questions x ON x.quiz_id=q.quiz_id
               GROUP BY q.quiz_id ORDER BY q.quiz_id DESC"""
        ).fetchall()
    return [dict(row) for row in rows]


def load_attempt(attempt_id: int) -> dict | None:
    with connect() as db:
        row = db.execute("SELECT * FROM attempts WHERE attempt_id=?", (attempt_id,)).fetchone()
    return dict(row) if row else None


def load_attempt_review(attempt_id: int) -> tuple[dict | None, list[dict]]:
    with connect() as db:
        attempt = db.execute(
            """SELECT a.*, q.subject, q.topic, q.difficulty
               FROM attempts a JOIN quizzes q ON q.quiz_id=a.quiz_id
               WHERE a.attempt_id=?""",
            (attempt_id,),
        ).fetchone()
        questions = (
            db.execute(
                "SELECT * FROM questions WHERE quiz_id=? ORDER BY question_id",
                (attempt["quiz_id"],),
            ).fetchall()
            if attempt else []
        )
    return (dict(attempt) if attempt else None), [dict(row) for row in questions]


def list_attempt_history(limit: int = 100) -> list[dict]:
    with connect() as db:
        rows = db.execute(
            """SELECT a.attempt_id, a.student_name, a.correct_count, a.total_count,
                      a.percentage, a.submitted_at, q.subject, q.topic, q.difficulty
               FROM attempts a JOIN quizzes q ON q.quiz_id=a.quiz_id
               ORDER BY a.attempt_id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_dashboard_stats() -> dict:
    """Return persistent quiz/attempt totals and the five latest attempts."""
    with connect() as db:
        quiz_stats = db.execute(
            """SELECT COUNT(DISTINCT q.quiz_id) AS quiz_count,
                      COUNT(x.question_id) AS question_count
               FROM quizzes q LEFT JOIN questions x ON x.quiz_id=q.quiz_id"""
        ).fetchone()
        attempt_stats = db.execute(
            """SELECT COUNT(*) AS attempt_count,
                      COALESCE(AVG(percentage), 0) AS average_score
               FROM attempts"""
        ).fetchone()
    return {
        "quiz_count": int(quiz_stats["quiz_count"]),
        "question_count": int(quiz_stats["question_count"]),
        "attempt_count": int(attempt_stats["attempt_count"]),
        "average_score": float(attempt_stats["average_score"]),
        "recent_attempts": list_attempt_history(limit=5),
    }
