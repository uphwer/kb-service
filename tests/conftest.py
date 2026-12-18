import os

# Отдельная тестовая база; задаётся до импорта приложения
os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL", "postgresql+psycopg://kb:kb@localhost:5432/kb_test"
)
os.environ["KAFKA_ENABLED"] = "false"

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def client():
    command.upgrade(Config("alembic.ini"), "head")
    from app.main import app

    with TestClient(app) as c:
        yield c
