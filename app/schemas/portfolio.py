"""
Pydantic schemas for portfolio recommendation requests and responses.

Request-side validation is layered:
  - Field validators reject structurally bad inputs (whitespace-only items,
    over-length fields, punctuation-only name/goal).
  - A model validator catches the obvious contradiction of the career goal
    appearing verbatim inside `skills`.
Semantic checks (is the goal a real career goal? are these real skills?)
live in the LLM prompt's VALIDATION block.
"""
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.common import LLMMeta
from app.utils.schema_validators import (
    normalize_alpha_string,
    normalize_string_list,
)


_MAX_NAME_LEN = 120
_MAX_FREEFORM_LEN = 200      # education, location free-text
_MAX_GOAL_LEN = 200
_MAX_SKILL_LEN = 80
_MAX_INTEREST_LEN = 80
_MAX_ITEMS = 100


class PortfolioRequest(BaseModel):
    """
    User profile input used to generate tailored portfolio project ideas.

    Only `name`, `skills`, and `goal` are required; the rest default to
    permissive placeholders so a minimal request still produces useful
    suggestions.
    """
    name: str = Field(..., min_length=1, max_length=_MAX_NAME_LEN,
                      examples=["Jane Doe"])
    education: str = Field(
        default="Not specified", max_length=_MAX_FREEFORM_LEN,
        examples=["B.S. Computer Science"],
    )
    skills: list[str] = Field(
        ..., min_length=1, max_length=_MAX_ITEMS,
        examples=[["Python", "SQL", "Pandas"]],
    )
    interests: list[str] = Field(
        default_factory=list,
        examples=[["machine learning", "data visualisation"]],
        max_length=_MAX_ITEMS,
    )
    experience: int = Field(
        default=0, ge=0, le=60, examples=[2],
        description="Years of professional experience.",
    )
    location: str = Field(
        default="Not specified", max_length=_MAX_FREEFORM_LEN,
        examples=["Remote"],
    )
    goal: str = Field(
        ..., min_length=2, max_length=_MAX_GOAL_LEN,
        examples=["Machine Learning Engineer"],
    )

    @field_validator("name")
    @classmethod
    def _v_name(cls, value: str) -> str:
        return normalize_alpha_string(
            value, field_label="Name", max_len=_MAX_NAME_LEN,
        )

    @field_validator("goal")
    @classmethod
    def _v_goal(cls, value: str) -> str:
        return normalize_alpha_string(
            value, field_label="Career goal", max_len=_MAX_GOAL_LEN,
        )

    @field_validator("skills")
    @classmethod
    def _v_skills(cls, value: list[str]) -> list[str]:
        return normalize_string_list(
            value, field_label="Skill", max_len=_MAX_SKILL_LEN,
        )

    @field_validator("interests")
    @classmethod
    def _v_interests(cls, value: list[str]) -> list[str]:
        return normalize_string_list(
            value, field_label="Interest", max_len=_MAX_INTEREST_LEN,
        )

    @model_validator(mode="after")
    def _cross_field_checks(self) -> "PortfolioRequest":
        # Pydantic FieldInfo false positive on the next attribute access.
        # pylint: disable=no-member
        goal_lower = self.goal.lower()
        if any(s.lower() == goal_lower for s in self.skills):
            raise ValueError(
                f"Career goal {self.goal!r} appears in skills — list discrete "
                "skills, not the role you're targeting."
            )
        return self


class PortfolioProject(BaseModel):
    """A single suggested portfolio project, progressively levelled."""
    title: str
    description: str
    difficulty: Literal["beginner", "intermediate", "advanced"]
    estimated_time: str
    technologies: list[str]
    skills_showcased: list[str]
    why_valuable: str
    resources: list[str]


class PortfolioResponse(BaseModel):
    """
    Structured payload: ranked project ideas plus portfolio-wide tips and
    GitHub best practices. `html_report_path` is set only when the route
    was hit with `?save_html=true`.
    """
    name: str
    goal: str
    projects: list[PortfolioProject]
    portfolio_tips: list[str]
    github_best_practices: list[str]
    llm_meta: Optional[LLMMeta] = None
    html_report_path: Optional[str] = None
