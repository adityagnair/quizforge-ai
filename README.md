# QuizForge AI

QuizForge AI is a Streamlit application for creating, taking, scoring, and reviewing multiple-choice quizzes. It validates generated quiz data with Pydantic and stores quizzes, questions, and attempts in SQLite.

## Features

- Generate 5–10 questions for a subject and topic at Easy or Medium difficulty.
- Choose clearly labelled offline mock mode or an optional OpenAI-compatible chat completions API.
- Validate question text, four non-empty options, the correct answer, explanation, and requested question count.
- Take a quiz with no answer preselected, submit it, and see your score, percentage, and answer explanations.
- Browse saved attempts and review the selected answers and explanations later.
- View quiz, question, and attempt totals with recent activity on the dashboard, and open a dedicated results page for submitted attempts.
- Preload sample quizzes for Python basics, SQL fundamentals, Data Structures, Operating Systems, and LLM Fundamentals at both difficulty levels.

## Requirements

- Python 3.10 or newer
- Git
- A Python virtual environment
- Streamlit, SQLite, and Pydantic (installed from `requirements.txt`)
- Optional: an API key and endpoint for an OpenAI-compatible model provider

SQLite is included with standard Python installations. The app creates `quiz_app.db` and its tables automatically on first launch.

## Setup and run

From the project directory, create and activate a virtual environment, install the requirements, and start Streamlit:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit (usually `http://localhost:8501`). On Windows, if PowerShell blocks activation, use `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal and activate the environment again.

## Generate a quiz

1. Open the app once. **Dashboard**, **Quiz Builder**, **Quiz Session**, **Results**, and **History & Review** are tabs within the same page and browser tab.
2. Enter a subject (for example, `Python basics`) and a specific topic (for example, `Loops and iteration`).
3. Select **Easy** or **Medium**, choose 5–10 questions, and choose a question source.
4. Select **Generate structured quiz**. The validated question preview is available in the expandable JSON preview, and the quiz is saved to SQLite.
5. Select the **Quiz Session** tab, choose the quiz, enter a student name, answer the questions, and submit.
6. Select **Results** to review the score and explanations, or **History & Review** to reopen an earlier attempt.

## Question sources

### Mock mode (offline)

Mock mode needs no network connection or API key and is labelled in the app. It uses a fixed bank of factual questions for Python basics, SQL fundamentals, Data Structures, Operating Systems, and LLM Fundamentals. Custom subjects require AI mode and a configured provider key.

### AI mode (optional)

Configure credentials in the environment before starting Streamlit. Do not put API keys in source files or commit them:

```powershell
$env:OPENAI_API_KEY = "your-key"
$env:OPENAI_MODEL = "gpt-4o-mini"
# Optional for an OpenAI-compatible provider:
$env:OPENAI_BASE_URL = "https://your-provider.example/v1"
streamlit run app.py
```

The API key is required for AI mode. `OPENAI_MODEL` defaults to `gpt-4o-mini`; `OPENAI_BASE_URL` is optional. The returned JSON is validated before it is saved. A valid schema does not guarantee factual accuracy, so review AI-generated questions before using them for assessment.

## Load sample data

On a fresh database, the app loads its sample dataset at startup so the dashboard and history pages have previous attempts to demonstrate. The data contains 10 sample quizzes (five subjects at both difficulty levels, five questions each) and six fictional submissions with varied scores and dates. Sample learner names are prefixed with `Demo`.

To load the same dataset manually, stop the app if it is running and execute:

```powershell
python seed_samples.py
```

This creates 10 sample quizzes: five subjects at both Easy and Medium difficulty, with five questions per quiz (50 questions total). It also creates one fictional **Sample Learner** perfect attempt and five dated **Demo** submissions with varied scores. The script skips existing subject/difficulty pairs and existing demo attempts, so it is safe to rerun. Restart Streamlit to see the samples.

Set `QUIZ_SEED_SAMPLES=0` before launching Streamlit to disable automatic sample loading on a fresh database.

Sample subjects:

- Python basics
- SQL fundamentals
- Data Structures
- Operating Systems
- LLM Fundamentals

The Medium sample questions use scenario framing; the seed bank is fixed sample content and does not call an LLM.

## Database design

The database file `quiz_app.db` is created alongside `app.py` and ignored by Git.

| Table | Purpose | Important fields |
| --- | --- | --- |
| `quizzes` | Quiz metadata | `quiz_id`, `subject`, `topic`, `difficulty`, `created_at` |
| `questions` | Quiz questions and answer keys | `question_id`, `quiz_id`, `question_text`, `option_a`–`option_d`, `correct_option`, `explanation` |
| `attempts` | Submitted student results | `attempt_id`, `quiz_id`, `student_name`, `answers_json`, `correct_count`, `total_count`, `percentage`, `submitted_at` |

`questions.quiz_id` and `attempts.quiz_id` link records to `quizzes.quiz_id`. The `attempts` table extends the two required tables to support saved results and review.

## Project files

- `app.py` — Streamlit entry point and shared navigation.
- `frontend/app_pages/` — quiz builder, quiz session, and history/review screens.
- `frontend/components.py` — shared presentation helpers.
- `backend/models.py` — validated quiz and question data models.
- `backend/quiz_service.py` — mock and AI quiz generation.
- `backend/database.py` — SQLite schema, persistence, and read operations.
- `backend/sample_data.py` — sample quiz bank loader.
- `seed_samples.py` — compatibility command that calls the backend sample loader.
- `requirements.txt` — Python dependencies.
- `tests/` — automated workflow and sample-data checks.
- `PROMPTS.md` — prompts and generation instructions used during development.
- `PROJECT_REPORT.md` — assessment report, workflow, design, testing notes, and limitations.

The frontend imports the backend services directly. Quiz generation, Pydantic validation, and SQLite access stay in `backend/`, so the presentation layer does not issue database queries itself. The UI uses Streamlit's built-in navigation and runs in the same Python process as those backend modules.

## Tests

Run the automated checks from the project directory:

```powershell
python -m unittest discover -s tests
```

The tests cover the offline quiz workflow and sample data loading. The optional external AI provider is not exercised without valid environment configuration.

## GitHub

The project repository is [github.com/adityagnair/quizforge-ai](https://github.com/adityagnair/quizforge-ai). To push future commits from a clone that already has this remote configured:

```powershell
git add README.md
git commit -m "Update project README"
git push
```

## Limitations and future improvements

- The offline bank covers the five built-in subjects; use a configured AI provider for a custom subject or for topic-specific question generation.
- Model-generated questions can be incorrect or ambiguous even when their JSON structure passes validation.
- The sample app has no authentication and student names/results should be treated as demonstration data, not sensitive production records.
- Possible improvements include instructor-managed question banks, exports, authentication, and richer question-level validation feedback.
