"""Wspólny format błędów: {status, message, errors} z polskimi komunikatami."""

from datetime import date
from typing import Literal

import pytest
from flask_openapi3 import APIBlueprint
from pydantic import BaseModel, Field, field_validator

from app.errors import ConflictError, ForbiddenError, NotFoundError
from app.listing import ListQuery
from app.services.files import FileValidationError


class SampleQuery(ListQuery):
    sort: Literal["name"] | None = None


class SampleBody(BaseModel):
    name: str = Field(min_length=3, max_length=10)
    found_on: date
    count: int = Field(ge=0)

    @field_validator("name")
    @classmethod
    def no_digits(cls, value: str) -> str:
        if any(ch.isdigit() for ch in value):
            raise ValueError("Nazwa nie może zawierać cyfr.")
        return value


@pytest.fixture
def client(app):
    bp = APIBlueprint("sample", __name__, url_prefix="/api/sample")

    @bp.get("/list")
    def sample_list(query: SampleQuery):
        return {"page": query.page}

    @bp.post("/body")
    def sample_body(body: SampleBody):
        return body.model_dump(mode="json"), 201

    @bp.get("/conflict")
    def sample_conflict():
        raise ConflictError("Wykorzystano już obie próby.")

    @bp.get("/forbidden")
    def sample_forbidden():
        raise ForbiddenError()

    @bp.get("/missing")
    def sample_missing():
        raise NotFoundError("Nie znaleziono przedmiotu.")

    @bp.get("/file")
    def sample_file():
        raise FileValidationError("Plik jest za duży.", status_code=413)

    @bp.get("/crash")
    def sample_crash():
        raise RuntimeError("szczegóły, których klient nie może zobaczyć")

    app.register_api(bp)
    return app.test_client()


def test_unknown_url_gives_json_404(client):
    response = client.get("/api/nie-ma-takiego")

    assert response.status_code == 404
    assert response.get_json() == {
        "status": 404,
        "message": "Nie znaleziono zasobu.",
        "errors": [],
    }


def test_wrong_method_gives_405_with_allow_header(client):
    response = client.delete("/api/health")

    assert response.status_code == 405
    assert response.get_json()["message"] == (
        "Ta metoda nie jest obsługiwana pod tym adresem."
    )
    assert "GET" in response.headers["Allow"]


def test_query_validation_errors_are_polish(client):
    response = client.get("/api/sample/list?page=0&per_page=abc&order=up&sort=x")

    assert response.status_code == 422
    body = response.get_json()
    assert body["message"] == "Niepoprawne dane."
    errors = {e["field"]: e["message"] for e in body["errors"]}
    assert errors == {
        "page": "Wartość nie może być mniejsza niż 1.",
        "per_page": "Wartość musi być liczbą całkowitą.",
        "order": "Dozwolone wartości: 'asc', 'desc'.",
        "sort": "Dozwolone wartości: 'name'.",
    }


def test_per_page_has_upper_limit(client):
    response = client.get("/api/sample/list?per_page=101")

    assert response.get_json()["errors"] == [
        {"field": "per_page", "message": "Wartość nie może być większa niż 100."}
    ]


def test_body_validation_errors_are_polish(client):
    response = client.post(
        "/api/sample/body", json={"name": "ab", "found_on": "15.12.2026"}
    )

    assert response.status_code == 422
    errors = {e["field"]: e["message"] for e in response.get_json()["errors"]}
    assert errors == {
        "name": "Wymagane co najmniej 3 znaków.",
        "found_on": "Niepoprawna data (format RRRR-MM-DD).",
        "count": "To pole jest wymagane.",
    }


def test_validator_message_is_passed_through(client):
    response = client.post(
        "/api/sample/body", json={"name": "abc1", "found_on": "2026-12-15", "count": 1}
    )

    assert response.get_json()["errors"] == [
        {"field": "name", "message": "Nazwa nie może zawierać cyfr."}
    ]


def test_valid_body_passes(client):
    response = client.post(
        "/api/sample/body",
        json={"name": "Portfel", "found_on": "2026-12-15", "count": 0},
    )

    assert response.status_code == 201


@pytest.mark.parametrize(
    ("url", "status", "message"),
    [
        ("/api/sample/conflict", 409, "Wykorzystano już obie próby."),
        ("/api/sample/forbidden", 403, "Nie masz uprawnień do tej operacji."),
        ("/api/sample/missing", 404, "Nie znaleziono przedmiotu."),
    ],
)
def test_service_errors_use_common_format(client, url, status, message):
    response = client.get(url)

    assert response.status_code == status
    assert response.get_json() == {"status": status, "message": message, "errors": []}


def test_file_service_error_is_mapped(client):
    response = client.get("/api/sample/file")

    assert response.status_code == 413
    assert response.get_json()["errors"] == [
        {"field": "file", "message": "Plik jest za duży."}
    ]


def test_too_large_request_gives_polish_413(app, client):
    app.config["MAX_CONTENT_LENGTH"] = 10

    response = client.post("/api/sample/body", json={"name": "x" * 100})

    assert response.status_code == 413
    assert response.get_json()["message"] == "Przesłane dane są za duże."


def test_unhandled_exception_gives_500_without_details(app, client):
    app.config["PROPAGATE_EXCEPTIONS"] = False

    response = client.get("/api/sample/crash")

    assert response.status_code == 500
    assert response.get_json()["message"] == (
        "Wystąpił błąd serwera. Spróbuj ponownie później."
    )
    assert "szczegóły" not in response.get_data(as_text=True)


def test_swagger_documents_422_as_error_response(client):
    spec = client.get("/api/docs/openapi.json").get_json()

    schema = spec["paths"]["/api/sample/list"]["get"]["responses"]["422"]["content"][
        "application/json"
    ]["schema"]
    assert schema == {"$ref": "#/components/schemas/ErrorResponse"}
    assert "ErrorResponse" in spec["components"]["schemas"]
