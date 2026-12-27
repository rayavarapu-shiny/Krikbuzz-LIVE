from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_home():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "Running"


def test_health():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_get_matches():
    response = client.get("/api/matches")

    assert response.status_code == 200
    assert "matches" in response.json()


def test_get_demo_balls():
    response = client.get("/api/matches/demo/balls")

    assert response.status_code == 200
    assert "balls" in response.json()