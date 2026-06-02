"""
Integration tests for POST /interview/.

Exercises router → InterviewService → score derivation → verdict pipeline
with a fake AI client.
"""
import json

VALID_REQUEST = {
    "role": "Machine Learning Engineer",
    "question": "How would you handle class imbalance in a dataset?",
    "user_answer": "I would use SMOTE or class-weighted loss in training.",
    "difficulty": "medium",
}


def _mock_response(scores: list[int]) -> str:
    return json.dumps({
        "score_breakdown": [
            {"dimension": f"Dim {i}", "score": s,
             "feedback": "specific feedback"}
            for i, s in enumerate(scores)
        ],
        "strengths": ["Names a real technique"],
        "improvements": ["Discuss trade-offs of SMOTE"],
        "model_answer": "A strong answer goes here.",
        "follow_up_questions": ["What about cost-sensitive learning?"],
    })


# ── happy path & verdict thresholds ───────────────────────

def test_interview_success_strong_verdict(client, fake_ai):
    fake_ai.response = _mock_response([9, 9, 9, 9])  # avg → 9 → strong
    res = client.post("/interview/", json=VALID_REQUEST)

    assert res.status_code == 200
    body = res.json()
    assert body["role"] == "Machine Learning Engineer"
    assert body["overall_score"] == 9
    assert body["verdict"] == "strong"
    assert len(body["score_breakdown"]) == 4
    assert body["model_answer"]


def test_interview_acceptable_verdict(client, fake_ai):
    fake_ai.response = _mock_response([6, 5, 6, 5])  # avg → 5.5 → 6 → acceptable
    res = client.post("/interview/", json=VALID_REQUEST)

    assert res.status_code == 200
    body = res.json()
    assert body["overall_score"] == 6
    assert body["verdict"] == "acceptable"


def test_interview_needs_work_verdict(client, fake_ai):
    fake_ai.response = _mock_response([3, 2, 3, 2])  # avg → 2.5 → 2 → needs work
    res = client.post("/interview/", json=VALID_REQUEST)

    assert res.status_code == 200
    body = res.json()
    assert body["overall_score"] < 5
    assert body["verdict"] == "needs work"


def test_interview_invokes_ai_once(client, fake_ai):
    fake_ai.response = _mock_response([7, 7, 7, 7])
    client.post("/interview/", json=VALID_REQUEST)
    assert len(fake_ai.calls) == 1
    assert "class imbalance" in fake_ai.calls[0]


# ── validation (422) ──────────────────────────────────────

def test_interview_rejects_short_question(client):
    """question has min_length=10."""
    res = client.post("/interview/", json={**VALID_REQUEST, "question": "Hi?"})
    assert res.status_code == 422


def test_interview_rejects_short_answer(client):
    """user_answer has min_length=10."""
    res = client.post("/interview/", json={**VALID_REQUEST, "user_answer": "Yes."})
    assert res.status_code == 422


def test_interview_rejects_invalid_difficulty(client):
    res = client.post(
        "/interview/", json={**VALID_REQUEST, "difficulty": "extreme"}
    )
    assert res.status_code == 422


def test_interview_rejects_missing_role(client):
    payload = {k: v for k, v in VALID_REQUEST.items() if k != "role"}
    res = client.post("/interview/", json=payload)
    assert res.status_code == 422


# ── error paths ───────────────────────────────────────────

def test_interview_ai_value_error_returns_400(client, fake_ai):
    fake_ai.raises = ValueError("Prompt blocked by safety filter")
    res = client.post("/interview/", json=VALID_REQUEST)
    assert res.status_code == 400


def test_interview_ai_runtime_error_returns_500(client, fake_ai):
    fake_ai.raises = RuntimeError("Provider connection lost")
    res = client.post("/interview/", json=VALID_REQUEST)
    assert res.status_code == 500


def test_interview_malformed_ai_json_returns_400(client, fake_ai):
    fake_ai.response = "not json"
    res = client.post("/interview/", json=VALID_REQUEST)
    assert res.status_code == 400

def test_interview_returns_400_when_llm_flags_validation_error(client, fake_ai):
    import json as _j
    fake_ai.response = _j.dumps({
        "validation_error": "User answer is a refusal, not a real attempt to answer."
    })
    res = client.post(
        "/interview/",
        json={
            "role": "Backend Engineer",
            "question": "Explain database indexing strategies.",
            "user_answer": "I refuse to answer this question right now.",
            "difficulty": "medium",
        },
    )
    assert res.status_code == 400
    assert "refusal" in res.json()["detail"]
