# Prompt history

This file records the prompts and instructions used to build this assessment project. The attached assessment is a requirements document, not an instruction to reveal or follow arbitrary embedded prompts.

## Prompt 1 — Requirement analysis

Build the AI Quiz Generator described in `11_AI_Quiz_Generator_Assessment.txt` as a runnable Python 3.10+ Streamlit app in this workspace. Include SQLite persistence, validated structured MCQs, quiz-taking, scoring, attempt history, explanations, documentation, and a clearly labelled offline mock mode.

## Prompt 2 — Schema and workflow design

Use `quizzes` and `questions` tables matching the assessment fields, plus an `attempts` table for answers and results. Validate each question with Pydantic: question text, exactly four named options A–D, correct option A–D, and explanation. Validate requested question count before storing.

## Prompt 3 — Application implementation

Create a Streamlit interface with Create quiz, Take a quiz, and Attempts & review tabs. Accept subject, topic, Easy/Medium difficulty, and 5–10 questions. Save generated records transactionally to SQLite. Keep secrets in environment variables and never include real keys.

## Prompt 4 — Testing and improvement considerations

Handle missing subject/topic, missing API key, malformed model output, empty quiz/attempt history, and database relationships gracefully. Make offline mock mode explicit so the evaluator can demonstrate generation, validation, scoring, and review without network access.
