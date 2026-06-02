"""
Integration tests for POST /career/recommend.

Exercises router → CareerRecommendService → enrichment → ranking pipeline
with a fake AI client injected via dependency override.
"""
import json

VALID_REQUEST = {
    "current_role": "Junior Data Analyst",
    "skills": ["Python", "SQL", "Tableau"],
    "years_experience": 2,
    "interests": ["machine learning"],
    "preferred_industries": ["fintech"],
    "experience_level": "junior",
}


def _mock_response(recs: list[dict]) -> str:
    return json.dumps({"recommendations": recs})


MOCK_SINGLE = _mock_response([
    {
        "role": "Machine Learning Engineer",
        "industry": "Fintech",
        "reasoning": "Strong analytics base maps to ML engineering.",
        "required_skills": ["Python", "SQL", "scikit-learn"],
        "estimated_transition_months": 8,
    }
])


# ── happy path ────────────────────────────────────────────

def test_career_recommend_success(client, fake_ai):
    fake_ai.response = MOCK_SINGLE
    res = client.post("/career/recommend", json=VALID_REQUEST)

    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 1
    assert body["based_on_skills"] == ["Python", "SQL", "Tableau"]
    rec = body["recommendations"][0]
    assert rec["role"] == "Machine Learning Engineer"
    assert "match_score" in rec
    assert "missing_skills" in rec
    assert 0.0 <= rec["match_score"] <= 1.0


def test_career_recommend_ranks_by_match_score_descending(client, fake_ai):
    """Service must rank suggestions by match_score desc.
    Skills=[Python,SQL,Tableau]. We craft 3 recs with increasing required-set
    overlap so the ranking is deterministic."""
    fake_ai.response = _mock_response([
        {  # 0/2 overlap → score 0.0
            "role": "Low Match", "industry": "X", "reasoning": "r",
            "required_skills": ["Rust", "Haskell"],
            "estimated_transition_months": 12,
        },
        {  # 2/2 overlap → score 1.0
            "role": "High Match", "industry": "X", "reasoning": "r",
            "required_skills": ["Python", "SQL"],
            "estimated_transition_months": 3,
        },
        {  # 1/2 overlap → score 0.5
            "role": "Medium Match", "industry": "X", "reasoning": "r",
            "required_skills": ["Python", "Go"],
            "estimated_transition_months": 6,
        },
    ])
    res = client.post("/career/recommend", json=VALID_REQUEST)

    assert res.status_code == 200
    roles = [r["role"] for r in res.json()["recommendations"]]
    assert roles == ["High Match", "Medium Match", "Low Match"]
    scores = [r["match_score"] for r in res.json()["recommendations"]]
    assert scores == sorted(scores, reverse=True)


def test_career_recommend_empty_recommendations(client, fake_ai):
    """AI returns no recommendations — service produces empty result, not error."""
    fake_ai.response = _mock_response([])
    res = client.post("/career/recommend", json=VALID_REQUEST)

    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 0
    assert body["recommendations"] == []


def test_career_recommend_invokes_ai_once_with_prompt(client, fake_ai):
    fake_ai.response = MOCK_SINGLE
    client.post("/career/recommend", json=VALID_REQUEST)
    assert len(fake_ai.calls) == 1
    assert "Junior Data Analyst" in fake_ai.calls[0]


# ── validation (422) ──────────────────────────────────────

def test_career_recommend_rejects_empty_skills(client):
    res = client.post("/career/recommend", json={**VALID_REQUEST, "skills": []})
    assert res.status_code == 422


def test_career_recommend_rejects_missing_current_role(client):
    payload = {k: v for k, v in VALID_REQUEST.items() if k != "current_role"}
    res = client.post("/career/recommend", json=payload)
    assert res.status_code == 422


def test_career_recommend_rejects_invalid_experience_level(client):
    res = client.post(
        "/career/recommend", json={**VALID_REQUEST, "experience_level": "expert"}
    )
    assert res.status_code == 422


def test_career_recommend_rejects_negative_years(client):
    res = client.post(
        "/career/recommend", json={**VALID_REQUEST, "years_experience": -1}
    )
    assert res.status_code == 422


# ── error paths ───────────────────────────────────────────

def test_career_recommend_ai_value_error_returns_400(client, fake_ai):
    fake_ai.raises = ValueError("Prompt blocked by safety filter")
    res = client.post("/career/recommend", json=VALID_REQUEST)
    assert res.status_code == 400


def test_career_recommend_ai_runtime_error_returns_500(client, fake_ai):
    fake_ai.raises = RuntimeError("Provider connection lost")
    res = client.post("/career/recommend", json=VALID_REQUEST)
    assert res.status_code == 500


def test_career_recommend_malformed_ai_json_returns_400(client, fake_ai):
    fake_ai.response = "not json"
    res = client.post("/career/recommend", json=VALID_REQUEST)
    assert res.status_code == 400

def test_career_returns_400_when_llm_flags_validation_error(client, fake_ai):
    """LLM-emitted `validation_error` → HTTP 400 with the LLM's detail."""
    import json as _j
    fake_ai.response = _j.dumps({
        "validation_error": "Skills are not recognisable as professional skills."
    })
    res = client.post(
        "/career/recommend",
        json={
            "current_role": "Junior Data Analyst",
            "skills": ["Python", "SQL"],
            "years_experience": 2,
            "interests": ["ml"],
            "preferred_industries": ["fintech"],
            "experience_level": "junior",
        },
    )
    assert res.status_code == 400
    assert "not recognisable" in res.json()["detail"]
