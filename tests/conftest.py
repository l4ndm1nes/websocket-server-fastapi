import os
import pytest
from fastapi.testclient import TestClient

os.environ["REDIS_URL"] = ""

from app.main import create_app
from app.api.dependencies import reset_managers
from app.config import get_settings


@pytest.fixture
def app():
    reset_managers()
    get_settings.cache_clear()
    return create_app()


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c

