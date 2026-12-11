# Quiz Studio — Project Report

## 1. Problem statement

Faculty need a repeatable way to prepare short multiple-choice revision quizzes. Quiz Studio accepts a subject, topic, difficulty, and size; validates generated records; lets a student submit answers; and saves the quiz and attempt for later review.

## 2. Features implemented

- Streamlit dashboard, quiz creation, quiz-taking, results/review, and attempt history pages.
- Easy/Medium difficulty and quiz sizes from 5 through 10 questions.
- Pydantic validation for question text, four A–D options, correct option, and explanation.
- Offline mock mode and optional OpenAI-compatible API mode configured by environment variables.
- SQLite persistence for quizzes, questions, and student attempts.
- Sample-data script for Python basics, SQL fundamentals, Data Structures, Operating Systems, and LLM Fundamentals at both difficulty levels.
- Input validation, missing API key handling, generation error display, and empty-history states.

## 3. Application architecture and workflow

`app.py` renders the dashboard, quiz builder, quiz session, results/review, and history screens as tabs within one Streamlit page and one browser tab. Each page module exposes a `render()` function. The `backend/` package owns Pydantic models, quiz generation, SQLite persistence, and sample loading; the frontend calls those services and contains no SQL. Database initialization is idempotent and runs on app start. Quiz flow: enter quiz details → generate via mock or API → validate exact count and schema → persist → answer → calculate score and percentage → save attempt → review choices and explanations. The dashboard reads quiz, question, and attempt totals from SQLite and shows the five latest attempts.

## 4. Database design

`quizzes` stores subject, topic, difficulty, and timestamp. `questions` stores the question, four options, answer key, and explanation, linked to its quiz with a foreign key. `attempts` stores sample student name, selected answer JSON, correct/total counts, percentage, and submission time. The assessment-required two tables are present; `attempts` supports the save-and-review feature.

Run `python seed_samples.py` to create five sample quizzes per difficulty pair (10 total), 50 question records, and one fictional sample attempt for review. The script skips existing sample subject/difficulty pairs and the demo attempt on later runs.

## 5. Screenshots

Capture the running application after setup to document these states:

1. Quiz Studio open in the browser.
2. A generated quiz preview showing the structured question JSON.
3. A completed quiz showing score and percentage.
4. Attempts & review showing saved attempt rows and explanations.
5. Validation feedback after submitting empty subject/topic fields.

The app was started locally and the UI flow was exercised with Streamlit's in-process runner. The computer browser could not reach the local port in this environment, so image captures could not be saved here. Capture these screens during evaluator setup; no fabricated screenshots are included.

## 6. Prompts used

See [PROMPTS.md](PROMPTS.md) for requirement, schema, implementation, and validation prompts.

## 7. Testing performed

`python -m unittest discover -s tests` passes (2 tests). The workflow test covers quiz-builder inputs, Pydantic-valid JSON output, persistence of a generated quiz, a 5/6 score (83%), and saved attempt history with explanations. Streamlit's installed `AppTest` does not currently expose segmented controls or support switching through this app's `st.navigation` pages, so the submission and review portion is exercised through the same backend services used by those pages. The sample-data test covers the five subjects and both difficulty levels. External model mode was not exercised because it requires provider credentials.

## 8. Limitations and improvements

- Offline mock mode is a demonstration bank and does not create topic-specific questions dynamically.
- AI quality depends on the configured provider; schema checks cannot guarantee factual correctness or a genuinely unambiguous answer.
- The demo uses a student-entered name and is not intended for sensitive or real student records.
- Future work could add per-question validation feedback, export, authentication, and an instructor-managed question bank.

## 9. Learning outcomes

The project demonstrates structured prompting, response validation, relational persistence, form validation, score calculation, error handling, environment-based secret configuration, and documentation of an AI-assisted workflow.
