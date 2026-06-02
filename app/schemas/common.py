"""
Shared Pydantic schemas used across multiple endpoints.
"""
from pydantic import BaseModel


class LLMMeta(BaseModel):
    """
    Metadata about a single LLM call: which model handled the request and the
    token usage it reported. Surfaced on API responses when the client opts in
    via the `include_meta` query parameter.
    """
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
