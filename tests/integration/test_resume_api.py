"""
Integration tests for POST /resume/analyze.

The PDF parser is mocked at the `app.utils.pdf_utils` boundary so the tests
don't need real PDF fixtures. We're verifying the route's validation rules
(content-type, empty file, size cap) and the wiring through to the service.
"""
import json
from unittest.mock import patch


def _multipart_pdf(content: bytes = b"%PDF-1.4 fake bytes", filename: str = "r.pdf"):
    """Build the kwargs httpx's TestClient expects for a multipart upload."""
    return {"files": {"file": (filename, content, "application/pdf")}}


def test_analyze_resume_happy_path(client, fake_ai):
    """End-to-end: upload PDF, get structured JSON back."""
    fake_ai.response = json.dumps({
        "summary": "Solid resume.",
        "strengths": ["Quantified bullets"],
        "improvements": ["Add Kubernetes mention"],
        "missing_keywords": ["Kubernetes"],
        "action_steps": ["Tailor headline"],
    })
    with patch(
        "app.services.resume_service.extract_text_from_pdf",
        return_value="RESUME TEXT",
    ):
        res = client.post("/resume/analyze", **_multipart_pdf())

    assert res.status_code == 200, res.text
    body = res.json()
    assert body["summary"] == "Solid resume."
    assert body["strengths"] == ["Quantified bullets"]
    assert body["llm_meta"] is None


def test_analyze_resume_include_meta_attaches_token_counts(client, fake_ai):
    fake_ai.response = json.dumps({
        "summary": "ok", "strengths": [], "improvements": [],
        "missing_keywords": [], "action_steps": [],
    })
    with patch(
        "app.services.resume_service.extract_text_from_pdf",
        return_value="T",
    ):
        res = client.post("/resume/analyze?include_meta=true", **_multipart_pdf())

    assert res.status_code == 200
    assert res.json()["llm_meta"]["model"] == "fake-model"


def test_analyze_resume_rejects_non_pdf_content_type(client):
    """Content-type validation: txt upload is rejected with 400."""
    files = {"file": ("notes.txt", b"plain text", "text/plain")}
    res = client.post("/resume/analyze", files=files)
    assert res.status_code == 400
    assert "PDF" in res.json()["detail"]


def test_analyze_resume_accepts_pdf_by_extension_when_content_type_missing(
    client, fake_ai,
):
    """If content-type is generic but filename ends in .pdf, accept it."""
    fake_ai.response = json.dumps({
        "summary": "ok", "strengths": [], "improvements": [],
        "missing_keywords": [], "action_steps": [],
    })
    files = {"file": ("resume.pdf", b"%PDF-1.4 fake", "application/octet-stream")}
    with patch(
        "app.services.resume_service.extract_text_from_pdf",
        return_value="TEXT",
    ):
        res = client.post("/resume/analyze", files=files)
    assert res.status_code == 200


def test_analyze_resume_rejects_empty_file(client):
    files = {"file": ("empty.pdf", b"", "application/pdf")}
    res = client.post("/resume/analyze", files=files)
    assert res.status_code == 400
    assert "empty" in res.json()["detail"].lower()


def test_analyze_resume_rejects_oversized_payload(client):
    """6 MB upload exceeds the 5 MB cap → 413 Payload Too Large."""
    big = b"\x00" * (6 * 1024 * 1024)
    files = {"file": ("big.pdf", big, "application/pdf")}
    res = client.post("/resume/analyze", files=files)
    assert res.status_code == 413


def test_analyze_resume_returns_400_when_pdf_has_no_text(client):
    """Scanned image PDF → extractor raises ValueError → route returns 400."""
    with patch(
        "app.services.resume_service.extract_text_from_pdf",
        side_effect=ValueError("PDF contains no extractable text."),
    ):
        res = client.post("/resume/analyze", **_multipart_pdf())
    assert res.status_code == 400
    assert "no extractable text" in res.json()["detail"]


def test_analyze_resume_returns_500_when_ai_blows_up(client, fake_ai):
    """A generic RuntimeError from the AI layer maps to HTTP 500."""
    fake_ai.raises = RuntimeError("provider exploded")
    with patch(
        "app.services.resume_service.extract_text_from_pdf",
        return_value="TEXT",
    ):
        res = client.post("/resume/analyze", **_multipart_pdf())
    assert res.status_code == 500
    assert res.json()["detail"] == "Resume analysis failed"

def test_resume_returns_400_when_llm_flags_non_resume_pdf(client, fake_ai):
    """LLM flags that the PDF text doesn't look like a resume → 400."""
    import json as _j
    from unittest.mock import patch as _patch
    fake_ai.response = _j.dumps({
        "validation_error": "The uploaded PDF does not appear to be a resume."
    })
    with _patch(
        "app.services.resume_service.extract_text_from_pdf",
        return_value="Once upon a time in a faraway kingdom...",
    ):
        res = client.post("/resume/analyze", **_multipart_pdf())
    assert res.status_code == 400
    assert "does not appear to be a resume" in res.json()["detail"]
