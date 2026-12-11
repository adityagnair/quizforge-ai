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

                app.text_input[0].set_value("Python basics")
                app.text_input[1].set_value("Loops")
                app.button[0].click().run(timeout=10)
                self.assertEqual(len(app.exception), 0)
                self.assertTrue(any("Created quiz" in message.value for message in app.success))
                answer_radios = [answer for answer in app.radio if answer.label.startswith("Answer ")]
                self.assertTrue(answer_radios)
                self.assertTrue(all(answer.value is None for answer in answer_radios))

                app.text_input[2].set_value("Sample Student")
                for answer in answer_radios:
                    answer.set_value("A")
                app.button[1].click().run(timeout=10)
                self.assertEqual(len(app.exception), 0)
                self.assertTrue(any("Submitted:" in message.value for message in app.success))
                self.assertTrue(any(metric.label == "Score" for metric in app.metric))


if __name__ == "__main__":
    unittest.main()
