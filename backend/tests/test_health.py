from app.services import health


def test_health_reports_ok_when_database_works(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "database": "ok"}


def test_health_returns_503_without_database(client, monkeypatch):
    monkeypatch.setattr(health, "database_ok", lambda session: False)

    response = client.get("/api/health")

    assert response.status_code == 503
    assert response.get_json() == {"status": "error", "database": "error"}


def test_swagger_and_openapi_schema_are_served(client):
    assert client.get("/api/docs/").status_code == 200
    assert client.get("/api/docs/swagger").status_code == 200

    spec = client.get("/api/docs/openapi.json").get_json()

    assert "/api/health" in spec["paths"]
    assert spec["components"]["securitySchemes"]["jwt"]["scheme"] == "bearer"
    assert spec["paths"]["/api/health"]["get"]["tags"] == ["system"]
