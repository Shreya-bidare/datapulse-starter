import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import MagicMock

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

# Prevent the real ML embedding library from loading during API tests.
mock_st = ModuleType("sentence_transformers")
mock_st.SentenceTransformer = MagicMock()
sys.modules["sentence_transformers"] = mock_st

from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "DataPulse API is running"}


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_openapi_documentation():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert response.json()["info"]["title"] == "DataPulse API"


def test_api_routes_are_registered():
    paths = app.openapi()["paths"]
    assert "/health" in paths
    assert "/api/auth/login" in paths
    assert "/api/knowledge/ask" in paths
    assert "/api/agent/run" in paths


def test_non_admin_cannot_approve_incident():
    from types import SimpleNamespace
    from app.dependencies import get_current_user

    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        username="test_viewer",
        role="viewer"
    )

    try:
        response = client.patch(
            "/api/incidents/1/approve",
            json={"status": "approved"}
        )
        assert response.status_code == 403
    finally:
        app.dependency_overrides.pop(get_current_user, None)
