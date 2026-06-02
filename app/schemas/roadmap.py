"""
Pydantic schemas for structured roadmap generation requests and responses.

Request-side validation is layered:
  - Field validators reject structurally bad inputs (whitespace-only items,
    over-length fields, punctuation-only target roles).
  - A model validator catches the obvious contradiction of the target role
    appearing verbatim inside `skill_gaps` (nothing left to learn).
Semantic checks (is this actually a real role? are these real learnable
skills?) live in the LLM prompt's VALIDATION block.
"""
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.common import LLMMeta
from app.utils.schema_validators import (
    normalize_alpha_string,
    normalize_string_list,
)


_MAX_SKILL_LEN = 80
_MAX_ROLE_LEN = 120
_MAX_SKILLS = 100


class RoadmapRequest(BaseModel):
    """
    Schema for validating user parameters required to generate a personalized roadmap.
    """
    skill_gaps: list[str] = Field(
        ..., min_length=1, max_length=_MAX_SKILLS,
        examples=[["scikit-learn", "Statistics", "ML pipelines"]],
    )
    target_role: str = Field(
        ..., min_length=2, max_length=_MAX_ROLE_LEN,
        examples=["Machine Learning Engineer"],
    )
    timeline_weeks: int = Field(
        default=12, ge=4, le=52, examples=[12],
    )

    @field_validator("skill_gaps")
    @classmethod
    def _v_skill_gaps(cls, value: list[str]) -> list[str]:
        return normalize_string_list(
            value, field_label="Skill gap", max_len=_MAX_SKILL_LEN,
        )

    @field_validator("target_role")
    @classmethod
    def _v_target_role(cls, value: str) -> str:
        return normalize_alpha_string(
            value, field_label="Target role", max_len=_MAX_ROLE_LEN,
        )

    @model_validator(mode="after")
    def _cross_field_checks(self) -> "RoadmapRequest":
        # Pydantic FieldInfo false positive on the next attribute access.
        # pylint: disable=no-member
        target_lower = self.target_role.lower()
        if any(s.lower() == target_lower for s in self.skill_gaps):
            raise ValueError(
                f"Target role {self.target_role!r} appears in skill_gaps — "
                "list the missing skills, not the role you're targeting."
            )
        return self


class WeeklyMilestone(BaseModel):
    """
    Schema representing the learning objectives and resources for a specific week.
    """
    week: int
    focus: str
    skills: list[str]
    resources: list[str]
    deliverable: str


class RoadmapResponse(BaseModel):
    """
    Schema defining the complete, structured payload returned after roadmap generation.
    """
    target_role: str
    timeline_weeks: int
    total_skills: int
    milestones: list[WeeklyMilestone]
    summary: str
    tips: list[str]
    llm_meta: Optional[LLMMeta] = None
    html_report_path: Optional[str] = None
