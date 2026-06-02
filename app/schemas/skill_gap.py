"""
Pydantic schemas for skill gap requests and responses.

Request-side validation is layered:
  - Field validators reject structurally bad inputs (whitespace-only entries,
    over-length items, punctuation-only role names) so we never burn a token
    on garbage.
  - A model validator catches the obvious contradiction of the target role
    already appearing verbatim in the candidate's current skills (nothing
    to analyse).
Semantic checks (is this actually a real role? are these real skills?) live
in the LLM prompt's VALIDATION block and surface via `validation_error`.
"""
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.common import LLMMeta
from app.utils.schema_validators import (
    normalize_alpha_string,
    normalize_string_list,
)


_MAX_SKILL_LEN = 80           # 80 chars is generous for any real skill name
_MAX_ROLE_LEN = 120           # 120 covers verbose titles like "Senior Staff ..."
_MAX_SKILLS = 100             # cap absolute count to bound the prompt


class SkillGapRequest(BaseModel):
    """
    Skill gap analysis request: the candidate's current skills plus the role
    they want to compare against, at a given experience level.
    """
    current_skills: list[str] = Field(
        ..., min_length=1, max_length=_MAX_SKILLS,
        examples=[["Python", "SQL", "Tableau"]],
    )
    target_role: str = Field(
        ..., min_length=2, max_length=_MAX_ROLE_LEN,
        examples=["Machine Learning Engineer"],
    )
    experience_level: Literal["junior", "mid", "senior"] = Field(
        default="mid", examples=["mid"],
    )

    @field_validator("current_skills")
    @classmethod
    def _v_skills(cls, value: list[str]) -> list[str]:
        return normalize_string_list(
            value, field_label="Skill", max_len=_MAX_SKILL_LEN,
        )

    @field_validator("target_role")
    @classmethod
    def _v_target_role(cls, value: str) -> str:
        return normalize_alpha_string(
            value, field_label="Target role", max_len=_MAX_ROLE_LEN,
        )

    @model_validator(mode="after")
    def _cross_field_checks(self) -> "SkillGapRequest":
        # pylint mis-types `self.target_role` as the FieldInfo descriptor
        # rather than the validated string; suppress its false positive.
        target_lower = self.target_role.lower()  # pylint: disable=no-member
        if any(s.lower() == target_lower for s in self.current_skills):
            raise ValueError(
                f"Target role {self.target_role!r} already appears in "
                "current_skills — there's no gap to analyse."
            )
        return self


class SkillPriority(BaseModel):
    """One missing skill plus its priority and a short rationale."""
    skill: str
    priority: Literal["critical", "important", "nice-to-have"]
    reason: str


class SkillGapResponse(BaseModel):
    """
    Detailed metrics for the skill gap against `target_role`.

    `match_percentage` is a UI-convenience integer derived from `match_score`
    (`int(round(match_score * 100))`); both are returned so clients can
    render a percentage without re-computing it.
    """
    target_role: str
    experience_level: str
    matched_skills: list[str]
    missing_skills: list[str]
    extra_skills: list[str]
    match_score: float = Field(ge=0.0, le=1.0)
    match_percentage: int
    prioritised_gaps: list[SkillPriority]
    summary: str
    next_step: str
    llm_meta: Optional[LLMMeta] = None
