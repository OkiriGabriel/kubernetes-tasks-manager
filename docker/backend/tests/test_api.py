import pytest

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_live_does_not_need_database(client):
    response = client.get("/api/live")
    assert response.status_code == 200
    assert response.get_json()["status"] == "alive"


def test_create_task_requires_text(client):
    response = client.post("/api/tasks", json={})
    assert response.status_code == 400
    assert "text" in response.get_json()["error"].lower()


def test_create_task_rejects_blank_text(client):
    response = client.post("/api/tasks", json={"text": "   "})
    assert response.status_code == 400


def test_create_task_rejects_non_string_text(client):
    response = client.post("/api/tasks", json={"text": 123})
    assert response.status_code == 400


def test_create_task_rejects_oversized_text(client):
    response = client.post("/api/tasks", json={"text": "x" * 501})
    assert response.status_code == 400


def test_unknown_route_returns_json_404(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.get_json()["error"] == "Endpoint not found"


def test_method_not_allowed(client):
    response = client.patch("/api/tasks")
    assert response.status_code == 405
