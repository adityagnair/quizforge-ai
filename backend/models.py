"""Validated quiz data models shared by the backend and frontend."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class MCQ(BaseModel):
    question: str = Field(min_length=8, max_length=500)
    options: dict[str, str]
    correct_option: Literal["A", "B", "C", "D"]
    explanation: str = Field(min_length=5, max_length=500)

    @field_validator("options")
    @classmethod
    def four_options(cls, value: dict[str, str]) -> dict[str, str]:
        if set(value) != {"A", "B", "C", "D"} or any(not x.strip() for x in value.values()):
            raise ValueError("Options must contain non-empty A, B, C, and D values.")
        return value


class QuizPayload(BaseModel):
    questions: list[MCQ]

