"""
Pydantic schemas for the Career Compass recommendation engine.

Request-side validation is layered:
  - Field validators reject structurally bad inputs (whitespace-only items,
    over-length fields, punctuation-only role names) before we ever spend a
    token on garbage.
  - A model validator catches obvious contradictions (current_role appearing
    verbatim inside `skills`, or wildly mismatched experience_level vs
    years_experience).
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


_MAX_SKILL_LEN = 80
_MAX_ROLE_LEN = 120
_MAX_INTEREST_LEN = 80
_MAX_INDUSTRY_LEN = 80
_MAX_ITEMS = 100


class CareerRecommendRequest(BaseModel):
    """
    Schema representing a request to generate career recommendations.

    Contains user profile details such as their current role, skills,
    experience depth, interests, and preferences.
    """
    current_role: str = Field(
        ..., min_length=2, max_length=_MAX_ROLE_LEN,
        examples=["Junior Data Analyst"],
    )
    skills: list[str] = Field(
        ..., min_length=1, max_length=_MAX_ITEMS,
        examples=[["Python", "SQL", "Tableau"]],
    )
    years_experience: int = Field(..., ge=0, le=50, examples=[2])
    interests: list[str] = Field(
        ..., min_length=1, max_length=_MAX_ITEMS,
        examples=[["machine learning", "product strategy"]],
    )
    preferred_industries: list[str] | None = Field(
        default=None, examples=[["fintech", "healthtech"]],
    )
    experience_level: Literal["junior", "mid", "senior"] = "mid"

    @field_validator("current_role")
    @classmethod
    def _v_current_role(cls, value: str) -> str:
        return normalize_alpha_string(
            value, field_label="Current role", max_len=_MAX_ROLE_LEN,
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

    @field_validator("preferred_industries")
    @classmethod
    def _v_industries(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return normalize_string_list(
            value, field_label="Preferred industry", max_len=_MAX_INDUSTRY_LEN,
        )

    @model_validator(mode="after")
    def _cross_field_checks(self) -> "CareerRecommendRequest":
        # Pydantic FieldInfo false positive on the next attribute access.
        # pylint: disable=no-member
        # 1. Current role shouldn't appear verbatim in the skills list.
        role_lower = self.current_role.lower()
        if any(s.lower() == role_lower for s in self.skills):
            raise ValueError(
                f"Current role {self.current_role!r} appears in skills — "
                "remove it; skills should be discrete capabilities."
            )
        # 2. Catch the most obvious experience_level / years_experience
        #    contradictions, while leaving softer mismatches to the LLM.
        if self.experience_level == "senior" and self.years_experience < 3:
            raise ValueError(
                "experience_level 'senior' is incompatible with "
                f"{self.years_experience} year(s) of experience."
            )
        if self.experience_level == "junior" and self.years_experience > 10:
            raise ValueError(
                "experience_level 'junior' is incompatible with "
                f"{self.years_experience} year(s) of experience."
            )
        return self


class CareerSuggestion(BaseModel):
    """
    Schema representing an enriched single career path recommendation.

    Includes calculated matching statistics and predicted timeframes.
    `estimated_transition_months` is None when the AI did not provide a usable value.
    """
    role: str
    industry: str
    reasoning: str
    required_skills: list[str]
    missing_skills: list[str]
    match_score: float = Field(ge=0.0, le=1.0)
    estimated_transition_months: Optional[int] = Field(default=None, ge=0)


class CareerRecommendResponse(BaseModel):
    """
    Schema representing the collection of ranked career recommendations.

    Returns the list of matching profiles, total results found, and the original
    skills set the recommendation run was based on.
    """
    recommendations: list[CareerSuggestion]
    total: int
    based_on_skills: list[str]
    llm_meta: Optional[LLMMeta] = None
