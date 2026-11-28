import pytest
from fastapi.testclient import TestClient
from backend.app.main import create_app
from backend.app.schemas.health import HealthResponse


@pytest.mark.parametrize("path", ["/health", "/api/v1/health"])
def test_health(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "CutOff Rehearse",
                               "version": "0.1.0", "environment": "development"}
    assert HealthResponse.model_validate(response.json()).status == "healthy"


@pytest.mark.parametrize("path", ["/docs", "/redoc"])
def test_documentation(client, path):
    assert client.get(path).status_code == 200


def test_openapi(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "CutOff Rehearse"
    assert schema["info"]["version"] == "0.1.0"
    for path in ("/health", "/api/v1/health"):
        assert schema["paths"][path]["get"]["responses"]["200"]["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/HealthResponse"}


def test_cors(client):
    allowed = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
    denied = client.get("/health", headers={"Origin": "https://untrusted.example"})
    assert "access-control-allow-origin" not in denied.headers


def test_configured_metadata_and_prefix(settings):
    configured = settings.model_copy(update={"app_name": "Test service", "environment": "testing",
                                              "api_prefix": "/api/v2"})
    with TestClient(create_app(configured)) as client:
        assert client.get("/api/v2/health").json()["service"] == "Test service"
        assert client.get("/health").json()["environment"] == "testing"
        assert client.get("/api/v1/health").status_code == 404
