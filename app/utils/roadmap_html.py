"""
Render a RoadmapResponse as a standalone HTML document.

Kept as a pure function so the API layer can wrap the result in an
HTMLResponse without pulling FastAPI types into the rendering logic, and so
unit tests can assert on the markup directly.
"""
from html import escape

from app.schemas.roadmap import RoadmapResponse
from app.utils.html_utils import meta_footer


_STYLE = """
  :root { color-scheme: light dark; }
  body { font: 16px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif;
         max-width: 820px; margin: 2rem auto; padding: 0 1rem; color: #1c1c1c; }
  h1 { font-size: 1.7rem; margin: 0; }
  h2 { font-size: 1.15rem; margin-top: 2rem; }
  .sub { color: #555; margin: 0.25rem 0 1.5rem; }
  .summary { background: #f5f5f7; border-left: 4px solid #1c1c1c;
             padding: 0.9rem 1.1rem; border-radius: 4px; margin-bottom: 1.5rem; }
  .week { border: 1px solid #d8d8df; border-radius: 6px;
          padding: 0.75rem 1rem; margin: 0.6rem 0; background: #fff; }
  .week-head { display: flex; align-items: baseline; gap: 0.7rem;
               font-weight: 600; margin-bottom: 0.3rem; }
  .week-num { background: #1c1c1c; color: #fff; padding: 0.1rem 0.55rem;
              border-radius: 4px; font-size: 0.78em; letter-spacing: 0.02em; }
  .skills { color: #555; font-size: 0.92em; margin: 0.2rem 0 0.4rem; }
  details summary { cursor: pointer; color: #555; font-size: 0.9em; user-select: none; }
  details[open] summary { margin-bottom: 0.4rem; }
  details ul { margin: 0.3rem 0 0.4rem 1.25rem; padding: 0; }
  .deliverable { font-size: 0.92em; color: #333; }
  .tips ul { padding-left: 1.25rem; }
  .tips li { margin: 0.25rem 0; }
  .meta { margin-top: 2rem; padding-top: 0.9rem;
          border-top: 1px solid #ddd; color: #777; font-size: 0.83em; }
"""


def _milestone_block(milestone) -> str:
    """Render one weekly milestone as a self-contained <article>."""
    resources = "".join(
        f"<li>{escape(r)}</li>" for r in milestone.resources
    ) or "<li><em>No resources listed</em></li>"
    return (
        '<article class="week">'
        '<div class="week-head">'
        f'<span class="week-num">Week {milestone.week}</span>'
        f"<span>{escape(milestone.focus or '(no focus given)')}</span>"
        "</div>"
        f'<div class="skills">{escape(", ".join(milestone.skills))}</div>'
        "<details>"
        "<summary>Resources &amp; deliverable</summary>"
        f"<ul>{resources}</ul>"
        f'<p class="deliverable"><strong>Deliverable:</strong> '
        f"{escape(milestone.deliverable or '—')}</p>"
        "</details>"
        "</article>"
    )


def render_roadmap_html(response: RoadmapResponse) -> str:
    """
    Build a complete, standalone HTML5 document for a RoadmapResponse.

    The output is self-contained (inline CSS, no external assets) so it can
    be saved as a `.html` file and opened directly, or returned to clients
    via `HTMLResponse`.
    """
    title = escape(response.target_role)
    weeks_html = "\n".join(_milestone_block(m) for m in response.milestones)
    tips_html = "".join(f"<li>{escape(t)}</li>" for t in response.tips)
    if not tips_html:
        tips_html = "<li><em>No tips provided.</em></li>"

    return (
        "<!doctype html>"
        '<html lang="en">'
        "<head>"
        '<meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>Roadmap — {title}</title>"
        f"<style>{_STYLE}</style>"
        "</head>"
        "<body>"
        f"<h1>{title}</h1>"
        f'<p class="sub">{response.timeline_weeks}-week roadmap · '
        f"{response.total_skills} skill"
        f"{'' if response.total_skills == 1 else 's'} to acquire</p>"
        f'<div class="summary">{escape(response.summary) or "<em>No summary provided.</em>"}</div>'
        '<section class="weeks">'
        f"{weeks_html}"
        "</section>"
        '<section class="tips">'
        "<h2>Tips</h2>"
        f"<ul>{tips_html}</ul>"
        "</section>"
        f"{meta_footer(response.llm_meta)}"
        "</body>"
        "</html>"
    )
