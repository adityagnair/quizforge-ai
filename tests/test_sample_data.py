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
                sample_rows = db.execute(
                    "SELECT student_name, correct_count, total_count, percentage, submitted_at FROM attempts ORDER BY attempt_id"
                ).fetchall()
                subjects = {row[0] for row in quiz_rows}
                levels = {row[1] for row in quiz_rows}
            finally:
                db.close()

            self.assertEqual(len(quiz_rows), 10)
            self.assertEqual(question_count, 50)
            self.assertEqual(attempt_count, 6)
            self.assertEqual(len({row[0] for row in sample_rows}), 6)
            self.assertEqual({row[1] for row in sample_rows}, {2, 3, 4, 5})
            self.assertTrue(all(row[2] == 5 for row in sample_rows))
            self.assertEqual({row[3] for row in sample_rows}, {40.0, 60.0, 80.0, 100.0})
            self.assertTrue(all(row[4] for row in sample_rows))
            self.assertEqual(subjects, set(seed_samples.BANK))
            self.assertEqual(levels, {"Easy", "Medium"})


if __name__ == "__main__":
    unittest.main()
