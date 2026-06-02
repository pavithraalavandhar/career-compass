"""
Shared HTML rendering helpers used by both `roadmap_html` and `portfolio_html`.

Kept in one place so report types share the exact same llm_meta footer markup
and styling — and so pylint's duplicate-code check stays clean across the
parallel renderers.
"""
from html import escape

from app.schemas.common import LLMMeta


def meta_footer(meta: LLMMeta | None) -> str:
    """
    Render the optional LLM meta footer when include_meta was set.

    Returns an empty string when `meta` is None so callers can splice the
    return value into a template without conditionals.
    """
    if meta is None:
        return ""
    return (
        '<footer class="meta">'
        f"Model: <code>{escape(meta.model)}</code> · "
        f"tokens — prompt: {meta.prompt_tokens}, "
        f"completion: {meta.completion_tokens}, "
        f"<strong>total: {meta.total_tokens}</strong>"
        "</footer>"
    )
