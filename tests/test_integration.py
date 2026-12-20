from decimal import Decimal


def test_create_customer(db_client):

    response = db_client.post("/customers", json={
        "name": "Maya",
        "email": "integration@example.com",
        "plan": "pro"
    })

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Maya"
    assert data["email"] == "integration@example.com"
    assert data["plan"] == "pro"
    assert "id" in data


#helper function 
def create_test_customer(db_client):
    response = db_client.post("/customers", json={
        "name": "Maya",
        "email": "test@example.com",
        "plan": "free"
    })

    assert response.status_code == 201

    return response.json()["id"]

def test_duplicate_email(db_client):
    create_test_customer(db_client)

    response = db_client.post("/customers", json={
        "name": "Maya",
        "email": "test@example.com",
        "plan": "free"
    })

    assert response.status_code == 409
    assert response.json()["detail"] == "Email already exists"

def test_record_usage(db_client):
    customer_id = create_test_customer(db_client)

    response = db_client.post("/usage", json={
        "customer_id": customer_id,
        "event_id": "evt_001",
        "api_calls": 2,
        "ai_tokens": 500
    })

    assert response.status_code == 201
    assert response.json()["event_id"] == "evt_001"

def test_duplicate_usage(db_client):
    customer_id = create_test_customer(db_client)

    event = {
        "customer_id": customer_id,
        "event_id": "evt_002",
        "api_calls": 1,
        "ai_tokens": 500
    }

    first = db_client.post("/usage", json=event)
    second = db_client.post("/usage", json=event)

    assert first.status_code == 201
    assert second.status_code == 409

    usage = db_client.get(
        f"/customers/{customer_id}/usage"
    ).json()

    assert usage["ai_tokens"]["used"] == 500
    assert usage["api_calls"]["used"] == 1

def test_api_calls_quota(db_client):
    customer_id = create_test_customer(db_client)

    response = db_client.post("/usage", json={
        "customer_id": customer_id,
        "event_id": "evt_003",
        "api_calls": 101,
        "ai_tokens": 100
    })

    assert response.status_code == 429
    assert response.json()["detail"] == "API calls quota exceeded"

def test_tokens_quota(db_client):
    customer_id = create_test_customer(db_client)

    response = db_client.post("/usage", json={
        "customer_id": customer_id,
        "event_id": "evt_004",
        "api_calls": 1,
        "ai_tokens": 10001
    })

    assert response.status_code == 429
    assert response.json()["detail"] == "AI tokens quota exceeded"

def test_billing_accuracy(db_client):
    customer_id = create_test_customer(db_client)

    response = db_client.post("/usage", json={
        "customer_id": customer_id,
        "event_id": "evt_005",
        "api_calls": 10,
        "ai_tokens": 1000
    })

    assert response.status_code == 201

    response = db_client.get(
        f"/customers/{customer_id}/billing"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["currency"] == "USD"

    assert Decimal(
        data["estimated_cost"]["total_cost"]
    ) == Decimal("0.03")