import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.models import QuizPayload
from streamlit.testing.v1 import AppTest


class AppWorkflowTests(unittest.TestCase):
    def test_generate_and_submit_offline_quiz(self):
        with tempfile.TemporaryDirectory() as directory:
            app_path = Path(__file__).parents[1] / "app.py"
            db_path = Path(directory) / "quiz_app.db"
            with patch.dict(os.environ, {"QUIZ_DB_PATH": str(db_path)}):
                app = AppTest.from_file(str(app_path)).run(timeout=10)
                self.assertEqual(len(app.exception), 0)
                self.assertEqual(
                    list(app.segmented_control(key="builder_difficulty").options),
                    ["Easy", "Medium"],
                )
                self.assertEqual(app.slider(key="builder_count").min, 5)
                self.assertEqual(app.slider(key="builder_count").max, 10)

                app.selectbox(key="builder_subject").set_value("Python basics")
                app.text_input(key="builder_topic").set_value("Loops")
                app.segmented_control(key="builder_difficulty").set_value("Medium")
                app.slider(key="builder_count").set_value(6)
                app.form_submit_button(key="generate_quiz").click().run(timeout=10)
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

                app.switch_page("frontend/app_pages/quiz_session.py").run(timeout=10)
                self.assertEqual(len(app.exception), 0)
                self.assertEqual(len(app.radio), 1)
                self.assertIsNone(app.radio[0].value)
                app.segmented_control(key="session_view_mode").set_value("Full list").run(timeout=10)
                self.assertEqual(len(app.exception), 0)
                self.assertEqual(len(app.radio), 6)
                self.assertTrue(all(answer.value is None for answer in app.radio))

                app.text_input(key="session_student_name").set_value("Sample Student")
                for index, answer in enumerate(app.radio):
                    answer.set_value("B" if index == 1 else "A")
                quiz_id = app.session_state["active_quiz_id"]
                app.button(key=f"submit_quiz_{quiz_id}").click().run(timeout=10)
                self.assertEqual(len(app.exception), 0)
                self.assertTrue(any("Submitted: 5 / 6 correct" in message.value for message in app.success))
                self.assertTrue(any("83%" in message.value for message in app.success))
                self.assertTrue(any(metric.label == "Score" for metric in app.metric))
                self.assertTrue(any(metric.label == "Incorrect" and metric.value == "1" for metric in app.metric))

                app.switch_page("frontend/app_pages/history_review.py").run(timeout=10)
                self.assertEqual(len(app.exception), 0)
                self.assertEqual(len(app.dataframe), 1)
                self.assertEqual(len(app.dataframe[0].value), 1)
                self.assertTrue(any("Foundational concepts" in caption.value for caption in app.caption))

            db = sqlite3.connect(db_path)
            try:
                quiz = db.execute(
                    "SELECT subject, topic, difficulty FROM quizzes"
                ).fetchone()
                self.assertEqual(quiz, ("Python basics", "Loops", "Medium"))
                self.assertEqual(db.execute("SELECT COUNT(*) FROM questions").fetchone()[0], 6)
                attempt = db.execute(
                    "SELECT correct_count, total_count, percentage FROM attempts"
                ).fetchone()
                self.assertEqual(attempt, (5, 6, 83.33))
            finally:
                db.close()


if __name__ == "__main__":
    unittest.main()
