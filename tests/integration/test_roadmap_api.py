"""
Integration tests for POST /roadmap/.

Exercises router → RoadmapService → assemble_roadmap pipeline with a fake AI.
"""
import json

VALID_REQUEST = {
    "skill_gaps": ["scikit-learn", "PyTorch", "Statistics"],
    "target_role": "Machine Learning Engineer",
    "timeline_weeks": 6,
}


def _mock_response(num_weeks: int = 6) -> str:
    milestones = [
        {
            "week": i + 1,
            "focus": f"Focus week {i + 1}",
            "skills": ["scikit-learn"] if i < 2 else ["PyTorch"],
            "resources": [f"Resource {i + 1}"],
            "deliverable": f"Deliverable for week {i + 1}",
        }
        for i in range(num_weeks)
    ]
    return json.dumps({
        "milestones": milestones,
        "summary": "Six-week journey from ML basics to a deployable project.",
        "tips": ["Code daily", "Build in public", "Review weekly"],
    })


# ── happy path ────────────────────────────────────────────

def test_roadmap_success(client, fake_ai):
    fake_ai.response = _mock_response(6)
    res = client.post("/roadmap/", json=VALID_REQUEST)

    assert res.status_code == 200
    body = res.json()
    assert body["target_role"] == "Machine Learning Engineer"
    assert body["timeline_weeks"] == 6
    assert body["total_skills"] == 3
    assert len(body["milestones"]) == 6
    assert body["milestones"][0]["week"] == 1
    assert body["summary"]
    assert len(body["tips"]) >= 1


def test_roadmap_truncates_ai_milestones_to_timeline(client, fake_ai):
    """AI may return more weeks than asked — assemble_roadmap caps to N."""
    fake_ai.response = _mock_response(12)
    res = client.post("/roadmap/", json={**VALID_REQUEST, "timeline_weeks": 4})

    assert res.status_code == 200
    body = res.json()
    assert body["timeline_weeks"] == 4
    assert len(body["milestones"]) == 4
    assert [m["week"] for m in body["milestones"]] == [1, 2, 3, 4]


def test_roadmap_invokes_ai_once(client, fake_ai):
    fake_ai.response = _mock_response(6)
    client.post("/roadmap/", json=VALID_REQUEST)
    assert len(fake_ai.calls) == 1
    assert "Machine Learning Engineer" in fake_ai.calls[0]


# ── validation (422) ──────────────────────────────────────

def test_roadmap_rejects_empty_skill_gaps(client):
    res = client.post("/roadmap/", json={**VALID_REQUEST, "skill_gaps": []})
    assert res.status_code == 422


def test_roadmap_rejects_missing_target_role(client):
    payload = {k: v for k, v in VALID_REQUEST.items() if k != "target_role"}
    res = client.post("/roadmap/", json=payload)
    assert res.status_code == 422


def test_roadmap_rejects_timeline_below_minimum(client):
    """timeline_weeks has ge=4 — 3 must fail."""
    res = client.post("/roadmap/", json={**VALID_REQUEST, "timeline_weeks": 3})
    assert res.status_code == 422


def test_roadmap_rejects_timeline_above_maximum(client):
    """timeline_weeks has le=52 — 60 must fail."""
    res = client.post("/roadmap/", json={**VALID_REQUEST, "timeline_weeks": 60})
    assert res.status_code == 422


# ── error paths ───────────────────────────────────────────

def test_roadmap_ai_value_error_returns_400(client, fake_ai):
    fake_ai.raises = ValueError("Prompt blocked by safety filter")
    res = client.post("/roadmap/", json=VALID_REQUEST)
    assert res.status_code == 400


def test_roadmap_ai_runtime_error_returns_500(client, fake_ai):
    fake_ai.raises = RuntimeError("Provider connection lost")
    res = client.post("/roadmap/", json=VALID_REQUEST)
    assert res.status_code == 500


def test_roadmap_malformed_ai_json_returns_400(client, fake_ai):
    fake_ai.response = "definitely not json"
    res = client.post("/roadmap/", json=VALID_REQUEST)
    assert res.status_code == 400

# ─── ?save_html=true side-effect ───────────────────────────────────────────

def test_roadmap_save_html_writes_file_and_returns_path(
    client, fake_ai, tmp_path, monkeypatch
):
    """
    With ?save_html=true, the endpoint writes an HTML file to the configured
    reports/ directory and surfaces its path on the JSON response.
    """
    # Redirect the helper's default directory to a tmp path so the test
    # doesn't pollute the real ./reports.
    monkeypatch.setattr(
        "app.utils.report_writer.DEFAULT_REPORTS_DIR", tmp_path
    )
    fake_ai.response = _mock_response(4)

    res = client.post("/roadmap/?save_html=true", json=VALID_REQUEST)
    assert res.status_code == 200

    body = res.json()
    assert body["html_report_path"] is not None
    saved = tmp_path / body["html_report_path"].rsplit("/", 1)[-1]
    assert saved.exists()
    assert "<h1>Machine Learning Engineer</h1>" in saved.read_text("utf-8")


def test_roadmap_default_does_not_write_html(client, fake_ai, tmp_path, monkeypatch):
    """Without the flag, no file is written and html_report_path stays None."""
    monkeypatch.setattr(
        "app.utils.report_writer.DEFAULT_REPORTS_DIR", tmp_path
    )
    fake_ai.response = _mock_response(4)

    res = client.post("/roadmap/", json=VALID_REQUEST)
    assert res.status_code == 200
    assert res.json()["html_report_path"] is None
    assert list(tmp_path.iterdir()) == []  # nothing got written


def test_roadmap_save_html_io_error_does_not_fail_request(
    client, fake_ai, tmp_path, monkeypatch
):
    """
    Disk-write failures must NOT propagate as HTTP 500 — the JSON contract is
    the primary deliverable. The path comes back as None and the failure is
    logged server-side.
    """
    # Point the writer at a path that can't be created (existing FILE, not dir).
    blocker = tmp_path / "not_a_dir"
    blocker.write_text("x")
    monkeypatch.setattr(
        "app.utils.report_writer.DEFAULT_REPORTS_DIR", blocker
    )
    fake_ai.response = _mock_response(4)

    res = client.post("/roadmap/?save_html=true", json=VALID_REQUEST)

    assert res.status_code == 200
    assert res.json()["html_report_path"] is None


def test_roadmap_returns_400_when_llm_flags_validation_error(client, fake_ai):
    import json as _j
    fake_ai.response = _j.dumps({
        "validation_error": "Skill gaps look like primitive data types, not learnable skills."
    })
    res = client.post("/roadmap/", json=VALID_REQUEST)
    assert res.status_code == 400
    assert "primitive data types" in res.json()["detail"]
