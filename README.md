# WebSocket Notification Server

FastAPI WebSocket server with graceful shutdown support.

## Features

- WebSocket endpoint `/ws` for real-time communication
- Automatic notifications every N seconds (configurable)
- Graceful shutdown with 30-minute timeout
- Multi-worker support with Redis Pub/Sub for global broadcast
- Docker support

## Project Structure

```
├── app/
│   ├── main.py                  # FastAPI application, lifespan
│   ├── config.py                # Configuration (pydantic-settings)
│   ├── core/
│   │   ├── connection_manager.py   # WebSocket connection tracking
│   │   ├── shutdown_manager.py     # Graceful shutdown logic
│   │   └── signals.py              # SIGTERM/SIGINT handlers
│   ├── api/
│   │   ├── websocket.py            # WebSocket endpoint
│   │   ├── routes.py               # REST endpoints
│   │   └── dependencies.py         # FastAPI dependencies (DI)
│   └── services/
│       ├── notification.py         # Periodic notifications
│       └── redis_broadcaster.py    # Redis Pub/Sub for multi-worker
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   ├── test_websocket.py
│   ├── test_connection_manager.py
│   └── test_shutdown_manager.py
├── static/
│   └── index.html               # Test WebSocket client
├── .env                         # Environment variables
├── Dockerfile
├── docker-compose.yml           # App + Redis
├── requirements.txt
└── requirements-dev.txt
```

## Installation

### Local

```bash
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

pip install -r requirements.txt
cp .env.example .env
```

### Docker

```bash
docker-compose up --build
```

## Running

### Single worker

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Multiple workers

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## Testing

### Run tests

```bash
pip install -r requirements-dev.txt
pytest -v
```

### WebSocket testing

1. Open http://localhost:8000
2. Click "Connect"
3. Send messages and receive notifications

### REST API

```bash
# Status
curl http://localhost:8000/status

# Broadcast
curl -X POST "http://localhost:8000/broadcast?message=Hello"

# Health check
curl http://localhost:8000/health
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Test client |
| `/ws` | WS | WebSocket |
| `/status` | GET | Server status |
| `/broadcast` | POST | Broadcast message |
| `/notify` | POST | Test notification |
| `/health` | GET | Health check |

## Graceful Shutdown

On SIGTERM/SIGINT:

1. Server stops accepting new connections
2. Waits for existing connections to close
3. Maximum wait time: 30 minutes
4. Logs progress every 5 seconds

### Multi-worker behavior

Each worker is a separate process:
- Has its own ConnectionManager
- Handles shutdown independently
- Waits only for its own connections

## Configuration (.env)

```env
APP_NAME=WebSocket Notification Server
DEBUG=false
HOST=0.0.0.0
PORT=8000
WORKERS=1
SHUTDOWN_TIMEOUT_MINUTES=30
SHUTDOWN_CHECK_INTERVAL_SECONDS=5
NOTIFICATION_INTERVAL_SECONDS=10
REDIS_URL=redis://localhost:6379  # Optional: enables multi-worker broadcast
```

### Redis for Multi-Worker Broadcast

When running with multiple workers, each worker has its own connection pool. Without Redis, a broadcast request only reaches clients connected to that specific worker.

**With `REDIS_URL` configured:**
- Broadcast messages are published to Redis Pub/Sub
- All workers subscribe to the channel
- All connected clients receive the message

**Without `REDIS_URL`:**
- Works fine for single worker
- For multiple workers: only clients on the receiving worker get the message

## Docker

```bash
# Build and run (includes Redis)
docker-compose up --build

# Stop (triggers graceful shutdown)
docker-compose stop
```

Docker Compose automatically starts Redis and configures `REDIS_URL` for multi-worker broadcast support.

### Multiple workers in Docker

By default, Dockerfile runs with 1 worker. To use multiple workers, modify the CMD in `Dockerfile`:

```dockerfile
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

Or override via docker-compose.yml:

```yaml
services:
  websocket-server:
    command: ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

**Note:** `stop_grace_period: 31m` in docker-compose.yml allows time for graceful shutdown (30 min timeout + 1 min buffer).
