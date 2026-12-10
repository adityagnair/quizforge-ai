import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import seed_samples


class SampleDataTests(unittest.TestCase):
    def test_seed_creates_all_subjects_and_difficulties_idempotently(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "quiz_app.db"
            with patch.object(seed_samples, "DB", db_path):
                seed_samples.main()
                seed_samples.main()

            db = sqlite3.connect(db_path)
            try:
                quiz_rows = db.execute("SELECT subject, difficulty FROM quizzes").fetchall()
                question_count = db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
                attempt_count = db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
                subjects = {row[0] for row in quiz_rows}
                levels = {row[1] for row in quiz_rows}
            finally:
                db.close()

            self.assertEqual(len(quiz_rows), 10)
            self.assertEqual(question_count, 50)
            self.assertEqual(attempt_count, 1)
            self.assertEqual(subjects, set(seed_samples.BANK))
            self.assertEqual(levels, {"Easy", "Medium"})


if __name__ == "__main__":
    unittest.main()
