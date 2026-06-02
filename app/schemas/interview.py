"""
Pydantic schemas for processing AI interview evaluations and scoring.

Request-side validation is layered:
  - Field validators reject structurally bad inputs (whitespace-only role,
    punctuation-only question, sub-substantive answer).
  - Question and answer fields require enough alphabetic content to be worth
    analysing — "idk" or "..." are not interview answers.
Semantic checks (is this a real interview question? does the answer actually
attempt to answer it?) live in the LLM prompt's VALIDATION block.
"""
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import LLMMeta
from app.utils.schema_validators import (
    normalize_alpha_string,
    normalize_substantive_text,
)


_MAX_ROLE_LEN = 120
_MAX_QUESTION_LEN = 4_000
_MAX_ANSWER_LEN = 8_000
_MIN_ALPHA_QUESTION = 10
_MIN_ALPHA_ANSWER = 8


class InterviewRequest(BaseModel):
    """
    Schema for validating incoming interview responses and difficulty parameters.
    """
    role: str = Field(
        ..., min_length=2, max_length=_MAX_ROLE_LEN,
        examples=["Machine Learning Engineer"],
    )
    question: str = Field(
        ..., min_length=10, max_length=_MAX_QUESTION_LEN,
        examples=["How would you handle class imbalance in a dataset?"],
    )
    user_answer: str = Field(
        ..., min_length=10, max_length=_MAX_ANSWER_LEN,
        examples=["I would use SMOTE or adjust class weights in the model."],
    )
    difficulty: Literal["easy", "medium", "hard"] = Field(
        default="medium",
        examples=["medium"],
    )

    @field_validator("role")
    @classmethod
    def _v_role(cls, value: str) -> str:
        return normalize_alpha_string(
            value, field_label="Role", max_len=_MAX_ROLE_LEN,
        )

    @field_validator("question")
    @classmethod
    def _v_question(cls, value: str) -> str:
        return normalize_substantive_text(
            value, field_label="Question",
            min_alpha_chars=_MIN_ALPHA_QUESTION,
            max_len=_MAX_QUESTION_LEN,
        )

    @field_validator("user_answer")
    @classmethod
    def _v_user_answer(cls, value: str) -> str:
        return normalize_substantive_text(
            value, field_label="User answer",
            min_alpha_chars=_MIN_ALPHA_ANSWER,
            max_len=_MAX_ANSWER_LEN,
        )


class ScoreDimension(BaseModel):
    """
    Schema evaluating granular performance metrics for a specific response dimension.
    """
    dimension: str
    score: int = Field(ge=0, le=10)
    feedback: str


class InterviewResponse(BaseModel):
    """
    Schema defining the structured AI evaluation and feedback payload returned to the user.
    """
    role: str
    question: str
    difficulty: str
    overall_score: int = Field(ge=0, le=10)
    score_breakdown: list[ScoreDimension]
    strengths: list[str]
    improvements: list[str]
    model_answer: str
    follow_up_questions: list[str]
    verdict: Literal["strong", "acceptable", "needs work"]
    llm_meta: Optional[LLMMeta] = None
