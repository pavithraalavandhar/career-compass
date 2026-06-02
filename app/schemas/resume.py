"""
Pydantic schemas for the resume analysis endpoint.

Input shape is a file upload (handled by the route via UploadFile), so this
module only declares the structured response the service returns after
parsing + LLM analysis.
"""
from typing import Optional
from pydantic import BaseModel

from app.schemas.common import LLMMeta


class ResumeResponse(BaseModel):
    """
    Structured AI feedback on an uploaded resume.

    `missing_keywords` lists industry-standard terms the resume should mention
    but doesn't; `action_steps` are concrete next-step suggestions.
    """
    summary: str
    strengths: list[str]
    improvements: list[str]
    missing_keywords: list[str]
    action_steps: list[str]
    llm_meta: Optional[LLMMeta] = None
