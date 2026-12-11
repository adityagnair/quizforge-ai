"""Quiz generation logic, independent of Streamlit presentation."""

from __future__ import annotations

import os

from .models import MCQ, QuizPayload


def mock_quiz(subject: str, topic: str, count: int, difficulty: str) -> QuizPayload:
    """Clearly labelled deterministic mock bank for offline demonstrations."""
    templates = [
        (f"In {topic}, what is the main purpose of a foundational concept?", "To solve a defined problem", "To increase file size", "To remove all user input", "To replace every other concept", "A", "Foundational concepts are designed to solve a specific class of problems."),
        (f"Which practice is generally recommended when learning {topic}?", "Test small examples", "Skip validation", "Ignore error messages", "Use unexplained values", "A", "Small examples make behavior easier to understand and verify."),
        (f"What should you do when a {topic} operation returns an unexpected result?", "Inspect inputs and assumptions", "Repeat it without changes", "Delete the documentation", "Assume the result is correct", "A", "Checking inputs and assumptions is a reliable first debugging step."),
        (f"Which statement best describes a good {topic} solution?", "It is clear and fits the requirements", "It hides all behavior", "It avoids meaningful names", "It never handles errors", "A", "A useful solution is understandable and meets the stated requirements."),
        (f"Why are examples useful for {topic}?", "They show how an idea behaves", "They guarantee no bugs", "They replace practice", "They remove the need to reason", "A", "Examples connect an abstract idea to observable behavior."),
        (f"Which action improves confidence in a {topic} result?", "Verify it with a known case", "Change several things at once", "Ignore edge cases", "Avoid checking output", "A", "A known case provides a simple check that the result is plausible."),
        (f"What is a sensible first step before applying {topic}?", "Understand the input and goal", "Choose a random output", "Skip the problem statement", "Assume all data is valid", "A", "Understanding the input and goal helps choose an appropriate method."),
        (f"Which habit helps make {topic} work maintainable?", "Use descriptive names", "Duplicate logic everywhere", "Hide important assumptions", "Remove useful comments", "A", "Descriptive names help readers understand intent."),
        (f"How should invalid data for {topic} be handled?", "Validate it and report a clear error", "Silently accept it", "Return an unrelated result", "Crash without context", "A", "Validation and clear errors help users correct invalid input."),
        (f"What is the value of reviewing a {topic} answer?", "It can reveal mistakes and improve understanding", "It makes the answer longer", "It guarantees perfection", "It avoids learning", "A", "Reviewing helps identify errors and reinforces the underlying idea."),
    ]
    if difficulty == "Medium":
        templates = [(q.replace("what is the main purpose", "which option best explains the role"), a, b, c, d, key, exp) for q, a, b, c, d, key, exp in templates]
    selected = templates[:count]
    # Add subject context without pretending these generic prompts are subject-specific facts.
    questions = [MCQ(question=q.replace("In {topic}", f"In {subject} / {topic}"), options={"A": a, "B": b, "C": c, "D": d}, correct_option=key, explanation=exp) for q, a, b, c, d, key, exp in selected]
    return QuizPayload(questions=questions)


def generate_quiz(subject: str, topic: str, count: int, difficulty: str, mode: str) -> QuizPayload:
    if mode == "Mock mode (offline)":
        return mock_quiz(subject, topic, count, difficulty)
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is missing. Choose mock mode or configure the API key.")
    from openai import OpenAI

    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    prompt = f"Create exactly {count} original {difficulty} multiple-choice questions for undergraduate learners about {subject}: {topic}. Return JSON only in this schema: {{\"questions\":[{{\"question\":string,\"options\":{{\"A\":string,\"B\":string,\"C\":string,\"D\":string}},\"correct_option\":\"A|B|C|D\",\"explanation\":string}}]}}. Ensure one unambiguous correct answer and concise explanations."
    client = OpenAI(api_key=api_key, base_url=os.getenv("OPENAI_BASE_URL") or None)
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.5,
    )
    raw = response.choices[0].message.content or ""
    payload = QuizPayload.model_validate_json(raw)
    if len(payload.questions) != count:
        raise ValueError(f"The model returned {len(payload.questions)} questions; {count} were requested.")
    return payload

