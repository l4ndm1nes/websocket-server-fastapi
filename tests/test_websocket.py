from fastapi.testclient import TestClient


def test_websocket_connect(client):
    with client.websocket_connect("/ws") as ws:
        data = ws.receive_text()
        assert "Connected" in data


def test_websocket_echo(client):
    with client.websocket_connect("/ws") as ws:
        ws.receive_text()
        ws.send_text("hello")
        response = ws.receive_text()
        assert "Echo: hello" in response


def test_websocket_multiple_clients(app):
    with TestClient(app) as client1, TestClient(app) as client2:
        with client1.websocket_connect("/ws") as ws1:
            ws1.receive_text()
            
            response = client1.get("/status")
            assert response.json()["active_connections"] == 1
            
            with client2.websocket_connect("/ws") as ws2:
                ws2.receive_text()
                
                response = client1.get("/status")
                assert response.json()["active_connections"] == 2


def test_broadcast_with_connection(client):
    with client.websocket_connect("/ws") as ws:
        ws.receive_text()
        
        response = client.post("/broadcast?message=hello")
        assert response.status_code == 200
        assert response.json()["status"] == "sent"
        
        msg = ws.receive_text()
        assert "[Broadcast] hello" in msg

