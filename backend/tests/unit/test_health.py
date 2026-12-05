from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint_returns_expected_structure():
    client = TestClient(app)
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["app_name"] == "PortfolioOS"
    assert "database" in data
    assert "redis" in data
    assert "llm_providers" in data
    assert set(data["llm_providers"].keys()) == {"gemini", "groq"}
