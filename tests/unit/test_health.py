from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_returns_successful_response() -> None:
    response = client.get("/")
    assert response.status_code == 200


def test_health_returns_http_200() -> None:
    assert client.get("/health").status_code == 200


def test_health_returns_expected_json() -> None:
    response = client.get("/health")
    assert response.json() == {
        "status": "healthy",
        "service": "prewise-lead-automation",
    }
