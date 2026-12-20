from fastapi.testclient import TestClient
from main import app

client = TestClient(app) # acts as virtual client that sends HTTP requests

def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()=={"status":"ok"}

def test_plans():
    response = client.get("/plans")

    assert response.status_code == 200

    data = response.json()

    assert "free" in data
    assert "pro" in data

    assert data["free"]["api_calls_limit"] == 100
    assert data["free"]["ai_tokens_limit"] == 10000

    assert data["pro"]["api_calls_limit"] == 1000
    assert data["pro"]["ai_tokens_limit"] == 100000   


def test_invalid_plan():
    response = client.post("/customers", json={
        "name": "Maya",
        "email": "maya@example.com",
        "plan": "premium"
    })

    assert response.status_code == 422

def test_negative_tokens():
    response = client.post("/usage", json={
        "customer_id": 1,
        "event_id": "test_001",
        "api_calls": 1,
        "ai_tokens": -500
    })

    assert response.status_code == 422


def test_missing_email():
    response = client.post("/customers", json={
        "name": "Maya",
        "plan": "free"
    })

    assert response.status_code == 422