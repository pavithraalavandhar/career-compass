"""
Smoke tests for system endpoints (/ and /health).

Career endpoint integration tests live in tests/integration/test_career_api.py
and use the fake-AI dependency-override pattern from tests/conftest.py.
"""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_returns_200():
    response = client.get("/")
    assert response.status_code == 200
    assert "Career Compass" in response.json()["message"]


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "ai_provider" in body