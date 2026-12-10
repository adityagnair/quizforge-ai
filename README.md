# Quiz Studio

A small Streamlit app for generating, taking, scoring, and reviewing undergraduate revision quizzes. It stores quizzes, questions, and attempts in SQLite (`quiz_app.db`). Mock mode works offline and is labelled sample content. Optional AI mode uses an OpenAI-compatible chat completions endpoint and validates its JSON response with Pydantic.

## Run locally

Requires Python 3.10+.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

For GitHub submission, create an empty repository in your GitHub account, then connect and push this local repository:

```powershell
git remote add origin https://github.com/<your-account>/<your-repository>.git
git branch -M main
git push -u origin main
```

The remote URL is intentionally left as a placeholder because the target GitHub account and repository are not specified. The virtual environment and local SQLite database are ignored by Git.

The database and tables are created automatically the first time the app starts. Create a quiz, then open **Take a quiz** to submit an attempt. **Attempts & review** lists saved results and explanations.

To preload the assessment's five sample subjects at both difficulty levels and a fictional Sample Learner review attempt, run `python seed_samples.py` before launching the app. The seed script skips sample subject/difficulty pairs and the demo attempt when already present.

## Optional AI mode

Set secrets in the process environment; do not commit them:

```powershell
$env:OPENAI_API_KEY = "your-key"
$env:OPENAI_MODEL = "gpt-4o-mini"
# Optional, for a compatible provider:
$env:OPENAI_BASE_URL = "https://your-provider.example/v1"
streamlit run app.py
```

Without an API key, use **Mock mode (offline)**. Mock questions are generic demonstration prompts, not subject-matter-specific claims.

## Data model

- `quizzes`: subject, topic, difficulty, creation time.
- `questions`: four options, correct option, and explanation for each quiz question.
- `attempts`: sample student name, selected answers, score, percentage, and submission time.

The extra `attempts` table supports the required save and review workflow. `.gitignore` excludes the generated database, virtual environment, and secrets.

See [PROJECT_REPORT.md](PROJECT_REPORT.md) for the project report and evidence checklist.

Run the automated checks with `python -m unittest discover -s tests`.

## Prompt history

The development prompt and schema/generation instructions are recorded in [PROMPTS.md](PROMPTS.md). Mock mode is supplied so all main flows remain demonstrable without a model service.
