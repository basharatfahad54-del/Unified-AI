from fastapi.testclient import TestClient

import main as local_entrypoint
from api.index import app as vercel_app
from app.main import app


client = TestClient(app)


def test_local_and_vercel_entrypoints_expose_the_same_app():
    assert local_entrypoint.app is app
    assert vercel_app is app


def test_health_and_docs_are_available():
    assert client.get("/health").status_code == 200

    docs = client.get("/docs")
    assert docs.status_code == 200
    assert "swagger-ui" in docs.text.lower()

    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    paths = openapi.json()["paths"]
    assert "/health" in paths
    assert "/v1/detect" in paths
    assert "/v1/humanize" in paths
    assert "/v1/documents/extract" in paths
    assert "/v1/reports/generate" in paths
    assert "/v1/history" in paths


def test_cors_allows_production_frontend_origin():
    response = client.options(
        "/health",
        headers={
            "Origin": "https://frontend-1tyd.vercel.app",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://frontend-1tyd.vercel.app"


def test_cors_allows_vercel_preview_origins():
    response = client.options(
        "/health",
        headers={
            "Origin": "https://unified-ai-git-main-example.vercel.app",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 200
    assert (
        response.headers["access-control-allow-origin"]
        == "https://unified-ai-git-main-example.vercel.app"
    )
