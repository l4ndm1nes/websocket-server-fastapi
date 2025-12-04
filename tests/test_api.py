def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "pid" in data


def test_status(client):
    response = client.get("/status")
    assert response.status_code == 200
    data = response.json()
    assert data["active_connections"] == 0
    assert data["accepting_connections"] is True


def test_broadcast_no_connections(client):
    response = client.post("/broadcast?message=test")
    assert response.status_code == 200
    assert response.json()["status"] == "sent"


def test_notify_no_connections(client):
    response = client.post("/notify")
    assert response.status_code == 200
    assert response.json()["status"] == "sent"


def test_index_page(client):
    response = client.get("/")
    assert response.status_code == 200

