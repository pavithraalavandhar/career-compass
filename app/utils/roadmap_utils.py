"""
Utility functions for parsing, assembling, and normalizing learning roadmaps.
"""
def assemble_roadmap(
    raw_milestones: list[dict],
    timeline_weeks: int
) -> list[dict]:
    """
    Normalizes raw AI milestones to match the requested weekly timeline boundaries.
    """
    roadmap = []
    for i, milestone in enumerate(raw_milestones[:timeline_weeks]):
        roadmap.append({
            "week"        : i + 1,
            "focus"       : milestone.get("focus", ""),
            "skills"      : milestone.get("skills", []),
            "resources"   : milestone.get("resources", []),
            "deliverable" : milestone.get("deliverable", "")
        })
    return roadmap
