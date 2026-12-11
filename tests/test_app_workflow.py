import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class AppWorkflowTests(unittest.TestCase):
    def test_generate_and_submit_offline_quiz(self):
        with tempfile.TemporaryDirectory() as directory:
            app_path = Path(__file__).parents[1] / "app.py"
            db_path = Path(directory) / "quiz_app.db"
            with patch.dict(os.environ, {"QUIZ_DB_PATH": str(db_path)}):
                app = AppTest.from_file(str(app_path)).run(timeout=10)
                self.assertEqual(len(app.exception), 0)

                app.selectbox(key="builder_subject").set_value("Python basics")
                app.text_input(key="builder_topic").set_value("Loops")
                app.form_submit_button(key="generate_quiz").click().run(timeout=10)
                self.assertEqual(len(app.exception), 0)
                self.assertTrue(any("saved with" in message.value for message in app.success))

                app.switch_page("frontend/app_pages/quiz_session.py").run(timeout=10)
                self.assertEqual(len(app.exception), 0)
                self.assertEqual(len(app.radio), 1)
                self.assertIsNone(app.radio[0].value)

                app.text_input(key="session_student_name").set_value("Sample Student")
                app.radio[0].set_value("A")
                quiz_id = app.session_state["active_quiz_id"]
                app.button(key=f"submit_quiz_{quiz_id}").click().run(timeout=10)
                self.assertEqual(len(app.exception), 0)
                self.assertTrue(any("Submitted:" in message.value for message in app.success))
                self.assertTrue(any(metric.label == "Score" for metric in app.metric))


if __name__ == "__main__":
    unittest.main()
