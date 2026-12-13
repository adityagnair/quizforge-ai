"""Create sample quizzes for all five assessment subjects at both difficulty levels."""

import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path

from backend.database import DB_PATH

DB = DB_PATH

# Each tuple: prompt, A, B, C, D, correct option, explanation.
BANK = {
    "Python basics": [
        ("Which keyword defines a function in Python?", "func", "def", "function", "lambda", "B", "The def keyword begins a named function definition."),
        ("What is the value of len([2, 4, 6])?", "2", "3", "4", "6", "B", "The list contains three elements."),
        ("Which type is mutable?", "tuple", "str", "list", "int", "C", "A list can be changed after it is created."),
        ("What does range(3) produce when iterated?", "1, 2, 3", "0, 1, 2", "0, 1, 2, 3", "3 only", "B", "range(3) starts at zero and stops before three."),
        ("Which expression checks whether x equals 5?", "x = 5", "x == 5", "x := 5", "x != 5", "B", "The double equals operator compares values."),
    ],
    "SQL fundamentals": [
        ("Which SQL command reads rows from a table?", "GET", "SELECT", "FETCH TABLE", "READ", "B", "SELECT retrieves data from one or more tables."),
        ("Which clause filters rows before grouping?", "ORDER BY", "WHERE", "HAVING", "LIMIT", "B", "WHERE filters input rows before grouping and aggregation."),
        ("Which key uniquely identifies a row?", "Foreign key", "Primary key", "Index only", "View key", "B", "A primary key uniquely identifies each table row."),
        ("Which function counts rows?", "SUM()", "COUNT()", "TOTAL()", "NUMBER()", "B", "COUNT() returns the number of rows or non-null values."),
        ("Which join keeps every row from the left table?", "INNER JOIN", "RIGHT JOIN", "LEFT JOIN", "CROSS JOIN", "C", "A LEFT JOIN preserves all left-side rows."),
    ],
    "Data Structures": [
        ("Which structure follows last-in, first-out order?", "Queue", "Stack", "Tree", "Graph", "B", "A stack removes the most recently added item first."),
        ("Which structure is commonly used for FIFO processing?", "Stack", "Queue", "Heap", "Set", "B", "A queue serves items in first-in, first-out order."),
        ("What is the average lookup time in a well-sized hash table?", "O(1)", "O(log n)", "O(n)", "O(n log n)", "A", "Hash tables provide constant-time average lookup under typical assumptions."),
        ("Which traversal visits a node before its descendants?", "Postorder", "Inorder", "Preorder", "Level-order only", "C", "Preorder processes the current node before its subtrees."),
        ("Which structure is suited to repeatedly extracting the smallest item?", "Min-heap", "Stack", "Linked list", "Hash set", "A", "A min-heap keeps the smallest element at its root."),
    ],
    "Operating Systems": [
        ("What is a process?", "A program in execution", "A file extension", "A network packet", "A compiler warning", "A", "A process is an executing program with associated state and resources."),
        ("Which component chooses the next runnable process?", "Scheduler", "Linker", "Loader only", "Shell prompt", "A", "The OS scheduler allocates CPU time among runnable tasks."),
        ("What does virtual memory provide?", "An abstraction of memory space", "A faster CPU clock", "A backup network", "A file format", "A", "Virtual memory gives processes a logical address space managed by the OS."),
        ("Which condition is necessary for deadlock?", "Circular wait", "Unlimited resources", "No processes", "Read-only memory", "A", "Circular wait is one of the necessary Coffman conditions for deadlock."),
        ("What is a context switch?", "Saving one task state and restoring another", "Deleting a process", "Formatting a disk", "Compiling a source file", "A", "The OS saves execution state for one task and loads another task's state."),
    ],
    "LLM Fundamentals": [
        ("What does a language model predict during generation?", "A likely next token", "A CPU instruction", "A database key", "A screen pixel", "A", "Autoregressive language models generate by predicting next tokens."),
        ("What is a token?", "A chunk of text processed by a model", "A user password", "A database table", "A network cable", "A", "Tokens are units such as word pieces or punctuation used by the model."),
        ("What does a larger temperature generally do?", "Increases output variability", "Guarantees factual answers", "Shortens every prompt", "Disables tokenization", "A", "Higher sampling temperature generally makes token selection more varied."),
        ("What is retrieval-augmented generation intended to do?", "Ground responses in retrieved information", "Train a model from scratch each request", "Remove the need for sources", "Compress every answer to one token", "A", "RAG retrieves relevant material and supplies it as generation context."),
        ("Why validate an LLM's JSON response?", "Generated output may not match the required schema", "JSON cannot contain text", "Models only return numbers", "Validation changes model weights", "A", "Validation catches missing, malformed, or out-of-range fields before use."),
    ],
}

# Deterministic, fictional history to make the dashboard and review flow useful
# on a fresh install. The day offsets keep the records visibly in the past.
SAMPLE_SUBMISSIONS = [
    ("Python basics", "Medium", "Demo learner - Aarav", 2, (1,)),
    ("SQL fundamentals", "Easy", "Demo learner - Mira", 4, (0, 3)),
    ("Data Structures", "Medium", "Demo learner - Dev", 6, (2,)),
    ("Operating Systems", "Easy", "Demo learner - Isha", 8, (0, 1, 4)),
    ("LLM Fundamentals", "Medium", "Demo learner - Rohan", 10, ()),
]


def main() -> None:
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS quizzes (
            quiz_id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL, topic TEXT NOT NULL,
            difficulty TEXT NOT NULL CHECK (difficulty IN ('Easy', 'Medium')),
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS questions (
            question_id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER NOT NULL REFERENCES quizzes(quiz_id) ON DELETE CASCADE,
            question_text TEXT NOT NULL, option_a TEXT NOT NULL, option_b TEXT NOT NULL,
            option_c TEXT NOT NULL, option_d TEXT NOT NULL,
            correct_option TEXT NOT NULL CHECK (correct_option IN ('A', 'B', 'C', 'D')),
            explanation TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS attempts (
            attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER NOT NULL REFERENCES quizzes(quiz_id),
            student_name TEXT NOT NULL, answers_json TEXT NOT NULL,
            correct_count INTEGER NOT NULL, total_count INTEGER NOT NULL,
            percentage REAL NOT NULL, submitted_at TEXT NOT NULL
        );
    """)
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    inserted = 0
    for subject, questions in BANK.items():
        for difficulty in ("Easy", "Medium"):
            existing = conn.execute(
                "SELECT quiz_id FROM quizzes WHERE subject=? AND difficulty=? LIMIT 1",
                (subject, difficulty),
            ).fetchone()
            if existing:
                continue
            cur = conn.execute(
                "INSERT INTO quizzes(subject, topic, difficulty, created_at) VALUES (?, ?, ?, ?)",
                (subject, subject, difficulty, stamp),
            )
            quiz_id = cur.lastrowid
            # Medium samples use scenario framing while preserving the same assessed concept.
            rows = []
            for q, a, b, c, d, key, explanation in questions:
                if difficulty == "Medium":
                    q = "Scenario: " + q
                rows.append((quiz_id, q, a, b, c, d, key, explanation))
            conn.executemany(
                "INSERT INTO questions(quiz_id, question_text, option_a, option_b, option_c, option_d, correct_option, explanation) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows
            )
            inserted += 1
    demo_quiz = conn.execute(
        "SELECT quiz_id FROM quizzes WHERE subject='Python basics' AND difficulty='Easy' ORDER BY quiz_id LIMIT 1"
    ).fetchone()
    if demo_quiz and not conn.execute(
        "SELECT 1 FROM attempts WHERE quiz_id=? AND student_name='Sample Learner' LIMIT 1",
        (demo_quiz[0],),
    ).fetchone():
        demo_questions = conn.execute(
            "SELECT question_id, correct_option FROM questions WHERE quiz_id=? ORDER BY question_id",
            (demo_quiz[0],),
        ).fetchall()
        correct_answers = {str(row[0]): row[1] for row in demo_questions}
        total = len(demo_questions)
        conn.execute(
            "INSERT INTO attempts(quiz_id, student_name, answers_json, correct_count, total_count, percentage, submitted_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (demo_quiz[0], "Sample Learner", json.dumps(correct_answers), total, total, 100.0, stamp),
        )

    for subject, difficulty, learner, days_ago, missed_indexes in SAMPLE_SUBMISSIONS:
        quiz = conn.execute(
            "SELECT quiz_id FROM quizzes WHERE subject=? AND difficulty=? ORDER BY quiz_id LIMIT 1",
            (subject, difficulty),
        ).fetchone()
        if not quiz or conn.execute(
            "SELECT 1 FROM attempts WHERE quiz_id=? AND student_name=? LIMIT 1",
            (quiz[0], learner),
        ).fetchone():
            continue
        questions = conn.execute(
            "SELECT question_id, correct_option FROM questions WHERE quiz_id=? ORDER BY question_id",
            (quiz[0],),
        ).fetchall()
        answers = {}
        for index, question in enumerate(questions):
            correct_option = question[1]
            answers[str(question[0])] = (
                "A" if correct_option != "A" else "B"
            ) if index in missed_indexes else correct_option
        total = len(questions)
        correct = sum(
            answers[str(question[0])] == question[1] for question in questions
        )
        submitted_at = (datetime.now().astimezone() - timedelta(days=days_ago)).isoformat(timespec="seconds")
        conn.execute(
            "INSERT INTO attempts(quiz_id, student_name, answers_json, correct_count, total_count, percentage, submitted_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (quiz[0], learner, json.dumps(answers), correct, total, round(correct / total * 100, 2), submitted_at),
        )
    conn.commit()
    totals = conn.execute("SELECT COUNT(*) AS quizzes, (SELECT COUNT(*) FROM questions) AS questions FROM quizzes").fetchone()
    attempts = conn.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
    conn.close()
    print(f"Added {inserted} sample quizzes ({totals[0]} total quizzes, {totals[1]} total questions, {attempts} saved attempts).")


if __name__ == "__main__":
    main()
