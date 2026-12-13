import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.models import QuizPayload
from backend.database import (
    get_dashboard_stats,
    initialize_db,
    load_attempt_review,
    load_quiz,
    list_attempt_history,
    save_attempt,
)
from streamlit.testing.v1 import AppTest


class AppWorkflowTests(unittest.TestCase):
    def test_generate_and_submit_offline_quiz(self):
        with tempfile.TemporaryDirectory() as directory:
            app_path = Path(__file__).parents[1] / "app.py"
            db_path = Path(directory) / "quiz_app.db"
            with patch.dict(
                os.environ,
                {"QUIZ_DB_PATH": str(db_path), "QUIZ_SEED_SAMPLES": "0"},
            ):
                initialize_db()
                app = AppTest.from_file(str(app_path)).run(timeout=10)
                self.assertEqual(len(app.exception), 0)
                self.assertEqual(app.session_state["builder_difficulty"], "Medium")
                self.assertEqual(app.slider(key="builder_count").min, 5)
                self.assertEqual(app.slider(key="builder_count").max, 10)

                app.selectbox(key="builder_subject").set_value("Python basics")
                app.run(timeout=10)
                app.selectbox(key="builder_topic").set_value("Control flow and loops")
                # AppTest does not expose Streamlit's segmented_control widget.
                app.session_state["builder_difficulty"] = "Medium"
                app.slider(key="builder_count").set_value(6)
                app.button(key="generate_quiz").click().run(timeout=10)
                self.assertEqual(len(app.exception), 0)
                self.assertTrue(any("saved with" in message.value for message in app.success))
                payload = json.loads(app.code[0].value)
                validated_payload = QuizPayload.model_validate(payload)
                self.assertEqual(len(validated_payload.questions), 6)
                self.assertEqual(len(payload["questions"]), 6)
                for question in payload["questions"]:
                    self.assertEqual(
                        set(question),
                        {"question", "options", "correct_option", "explanation"},
                    )
                    self.assertEqual(set(question["options"]), {"A", "B", "C", "D"})
                    self.assertIn(question["correct_option"], {"A", "B", "C", "D"})
                    self.assertTrue(question["explanation"].strip())
                self.assertTrue(app.json)

                quiz_id = app.session_state["active_quiz_id"]
                _, stored_questions = load_quiz(quiz_id)
                # AppTest does not support st.navigation page switching in this installed version,
                # so exercise the same submission and review services directly.
                answers = {}
                for index, question in enumerate(stored_questions):
                    selected = question["correct_option"]
                    if index == 0:
                        selected = "A" if selected != "A" else "B"
                    answers[str(question["question_id"])] = selected
                correct = sum(
                    answers[str(question["question_id"])] == question["correct_option"]
                    for question in stored_questions
                )
                attempt_id = save_attempt(quiz_id, "Sample Student", answers, correct, 6)
                self.assertEqual((correct, round(correct / 6 * 100)), (5, 83))
                attempt, reviewed_questions = load_attempt_review(attempt_id)
                self.assertEqual(attempt["correct_count"], 5)
                self.assertEqual(attempt["total_count"], 6)
                self.assertEqual(len(reviewed_questions), 6)
                self.assertTrue(all(question["explanation"].strip() for question in reviewed_questions))
                self.assertEqual(list_attempt_history()[0]["student_name"], "Sample Student")
                stats = get_dashboard_stats()
                self.assertEqual(stats["quiz_count"], 1)
                self.assertEqual(stats["question_count"], 6)
                self.assertEqual(stats["attempt_count"], 1)
                self.assertAlmostEqual(stats["average_score"], 83.33)
                self.assertEqual(len(stats["recent_attempts"]), 1)

            db = sqlite3.connect(db_path)
            try:
                quiz = db.execute(
                    "SELECT subject, topic, difficulty FROM quizzes"
                ).fetchone()
                self.assertEqual(quiz, ("Python basics", "Control flow and loops", "Medium"))
                self.assertEqual(db.execute("SELECT COUNT(*) FROM questions").fetchone()[0], 6)
                attempt = db.execute(
                    "SELECT correct_count, total_count, percentage FROM attempts"
                ).fetchone()
                self.assertEqual(attempt, (5, 6, 83.33))
            finally:
                db.close()


if __name__ == "__main__":
    unittest.main()
