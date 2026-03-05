import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
import sys
import os

# Ensure app can be imported without real DB/Redis
os.environ["DATABASE_URL"] = "postgresql+asyncpg://test:test@localhost:5432/test"
os.environ["REDIS_URL"] = "redis://localhost:6379"

from app import app

client = TestClient(app)

# Health endpoints

def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

# GET /tasks

def test_get_tasks_returns_list():
    mock_row = MagicMock()
    mock_row.id = 1
    mock_row.title = "Test task"
    mock_row.description = "A description"
    mock_row.completed = False
    mock_row.created_at = datetime(2026, 1, 1, 12, 0, 0)

    mock_result = MagicMock()
    mock_result.fetchall.return_value = [mock_row]

    mock_session = AsyncMock()
    mock_session.execute.return_value = mock_result
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=False)

    mock_redis = AsyncMock()
    mock_redis.get.return_value = None
    mock_redis.setex = AsyncMock()

    with patch("app.AsyncSessionLocal", return_value=mock_session), \
         patch("app.redis_client", mock_redis):
        response = client.get("/tasks")

    assert response.status_code == 200
    assert isinstance(response.json(), list)

# GET /tasks/{id}

def test_get_task_not_found():
    mock_result = MagicMock()
    mock_result.fetchone.return_value = None

    mock_session = AsyncMock()
    mock_session.execute.return_value = mock_result
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=False)

    with patch("app.AsyncSessionLocal", return_value=mock_session):
        response = client.get("/tasks/999")

    assert response.status_code == 404

# POST /tasks 

def test_create_task():
    mock_row = MagicMock()
    mock_row.id = 1
    mock_row.title = "New task"
    mock_row.description = "Some description"
    mock_row.completed = False
    mock_row.created_at = datetime(2026, 1, 1, 12, 0, 0)

    mock_result = MagicMock()
    mock_result.fetchone.return_value = mock_row

    mock_session = AsyncMock()
    mock_session.execute.return_value = mock_result
    mock_session.commit = AsyncMock()
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=False)

    mock_redis = AsyncMock()
    mock_redis.delete = AsyncMock()

    with patch("app.AsyncSessionLocal", return_value=mock_session), \
         patch("app.redis_client", mock_redis):
        response = client.post("/tasks", json={
            "title": "New task",
            "description": "Some description",
            "completed": False
        })

    assert response.status_code == 201
    assert response.json()["title"] == "New task"

# DELETE /tasks/{id}

def test_delete_task_not_found():
    mock_result = MagicMock()
    mock_result.fetchone.return_value = None

    mock_session = AsyncMock()
    mock_session.execute.return_value = mock_result
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=False)

    with patch("app.AsyncSessionLocal", return_value=mock_session):
        response = client.delete("/tasks/999")

    assert response.status_code == 404
