from fastapi.testclient import TestClient

from app.main import app


def test_system_health_response_shape() -> None:
    client = TestClient(app)

    response = client.get("/api/v1/common/system/health", headers={"X-Trace-ID": "trace-test"})

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["msg"] == "success"
    assert body["data"]["status"] == "ok"
    assert body["trace_id"] == "trace-test"
    assert response.headers["X-Trace-ID"] == "trace-test"


def test_openapi_uses_english_system_tag() -> None:
    client = TestClient(app)

    response = client.get("/openapi.json")

    assert response.status_code == 200
    openapi = response.json()
    assert openapi["paths"]["/api/v1/common/system/health"]["get"]["tags"] == ["system"]
