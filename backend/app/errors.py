"""Wspólny format błędów JSON z polskimi komunikatami.

Każdy błąd API ma postać ``ErrorResponse``::

    {"status": 422,
     "message": "Niepoprawne dane.",
     "errors": [{"field": "per_page",
                 "message": "Wartość nie może być większa niż 100."}]}

Serwisy zgłaszają błędy przez wyjątki z tego modułu, np.
``raise ConflictError("Wykorzystano już obie próby.")``. Endpoint nie musi ich
łapać: zamienia je na odpowiedź ``register_error_handlers``.
"""

from flask import Flask, Response, jsonify
from pydantic import BaseModel, Field, ValidationError
from werkzeug.exceptions import HTTPException

from app.services.files import FileValidationError


class FieldError(BaseModel):
    field: str = Field(description="Pole, którego dotyczy błąd, np. `per_page`")
    message: str


class ErrorResponse(BaseModel):
    status: int = Field(description="Kod HTTP")
    message: str = Field(description="Komunikat dla użytkownika (po polsku)")
    errors: list[FieldError] = Field(
        default_factory=list, description="Błędy poszczególnych pól"
    )


# Wyjątki dla serwisów


class ApiError(Exception):
    """Błąd zwracany klientowi. Podklasy ustalają kod i domyślny komunikat."""

    status_code = 400
    default_message = "Niepoprawne żądanie."

    def __init__(
        self, message: str | None = None, *, errors: list[FieldError] | None = None
    ) -> None:
        self.message = message or self.default_message
        self.errors = errors or []
        super().__init__(self.message)


class BadRequestError(ApiError):
    status_code = 400
    default_message = "Niepoprawne żądanie."


class UnauthorizedError(ApiError):
    status_code = 401
    default_message = "Musisz się zalogować."


class ForbiddenError(ApiError):
    status_code = 403
    default_message = "Nie masz uprawnień do tej operacji."


class NotFoundError(ApiError):
    status_code = 404
    default_message = "Nie znaleziono zasobu."


class ConflictError(ApiError):
    status_code = 409
    default_message = "Operacja jest niemożliwa w obecnym stanie zasobu."


class ValidationFailedError(ApiError):
    """Błąd walidacji wykryty w serwisie (np. data końcowa przed początkową)."""

    status_code = 422
    default_message = "Niepoprawne dane."

    @classmethod
    def for_field(cls, field: str, message: str) -> "ValidationFailedError":
        return cls(errors=[FieldError(field=field, message=message)])


# Komunikaty dla kodów HTTP zgłaszanych przez Flaska, Werkzeug i rozszerzenia
# (np. 404 dla nieznanego adresu, 405, 413, 429 z Flask-Limiter).
HTTP_MESSAGES = {
    400: "Niepoprawne żądanie.",
    401: "Musisz się zalogować.",
    403: "Nie masz uprawnień do tej operacji.",
    404: "Nie znaleziono zasobu.",
    405: "Ta metoda nie jest obsługiwana pod tym adresem.",
    409: "Operacja jest niemożliwa w obecnym stanie zasobu.",
    413: "Przesłane dane są za duże.",
    415: "Nieobsługiwany format danych.",
    422: "Niepoprawne dane.",
    429: "Za dużo żądań. Spróbuj ponownie za chwilę.",
    500: "Wystąpił błąd serwera. Spróbuj ponownie później.",
    503: "Usługa jest chwilowo niedostępna.",
}


def error_response(
    status: int, message: str | None = None, errors: list[FieldError] | None = None
) -> Response:
    body = ErrorResponse(
        status=status,
        message=message or HTTP_MESSAGES.get(status, "Wystąpił błąd."),
        errors=errors or [],
    )
    response = jsonify(body.model_dump())
    response.status_code = status
    return response


# Błędy walidacji Pydantic (parametry, body, ścieżka) po polsku

_PYDANTIC_MESSAGES = {
    "missing": "To pole jest wymagane.",
    "string_too_short": "Wymagane co najmniej {min_length} znaków.",
    "string_too_long": "Dozwolone najwyżej {max_length} znaków.",
    "too_short": "Wymagane co najmniej {min_length} elementów.",
    "too_long": "Dozwolone najwyżej {max_length} elementów.",
    "greater_than": "Wartość musi być większa niż {gt}.",
    "greater_than_equal": "Wartość nie może być mniejsza niż {ge}.",
    "less_than": "Wartość musi być mniejsza niż {lt}.",
    "less_than_equal": "Wartość nie może być większa niż {le}.",
    "int_parsing": "Wartość musi być liczbą całkowitą.",
    "int_type": "Wartość musi być liczbą całkowitą.",
    "int_from_float": "Wartość musi być liczbą całkowitą.",
    "float_parsing": "Wartość musi być liczbą.",
    "float_type": "Wartość musi być liczbą.",
    "decimal_parsing": "Wartość musi być liczbą.",
    "decimal_type": "Wartość musi być liczbą.",
    "decimal_max_digits": "Liczba ma za dużo cyfr.",
    "decimal_max_places": "Dozwolone najwyżej {decimal_places} miejsca po przecinku.",
    "bool_parsing": "Wartość musi być typu tak/nie (true/false).",
    "bool_type": "Wartość musi być typu tak/nie (true/false).",
    "string_type": "Wartość musi być tekstem.",
    "string_pattern_mismatch": "Wartość ma niepoprawny format.",
    "literal_error": "Dozwolone wartości: {expected}.",
    "enum": "Dozwolone wartości: {expected}.",
    "date_parsing": "Niepoprawna data (format RRRR-MM-DD).",
    "date_from_datetime_parsing": "Niepoprawna data (format RRRR-MM-DD).",
    "date_type": "Niepoprawna data (format RRRR-MM-DD).",
    "datetime_parsing": "Niepoprawna data i godzina (format ISO 8601).",
    "datetime_from_date_parsing": "Niepoprawna data i godzina (format ISO 8601).",
    "datetime_type": "Niepoprawna data i godzina (format ISO 8601).",
    "timezone_aware": "Data i godzina musi zawierać strefę czasową.",
    "list_type": "Wartość musi być listą.",
    "dict_type": "Niepoprawna struktura danych.",
    "model_type": "Niepoprawna struktura danych.",
    "model_attributes_type": "Niepoprawna struktura danych.",
    "json_invalid": "Niepoprawny JSON.",
    "json_type": "Niepoprawny JSON.",
    "extra_forbidden": "Nieznane pole.",
    "uuid_parsing": "Niepoprawny identyfikator.",
    "uuid_type": "Niepoprawny identyfikator.",
    "url_parsing": "Niepoprawny adres URL.",
    "url_type": "Niepoprawny adres URL.",
}


def translate_pydantic_error(error: dict) -> str:
    """Komunikat po polsku dla jednego błędu Pydantic.

    W walidatorach modeli piszemy ``raise ValueError("komunikat po polsku")``:
    taki komunikat trafia do klienta bez zmian.
    """
    kind = error["type"]
    ctx = error.get("ctx") or {}
    if kind == "value_error":
        message = str(ctx.get("error", ""))
        if message.startswith("value is not a valid email address"):
            return "Niepoprawny adres e-mail."
        return message or "Niepoprawna wartość."
    template = _PYDANTIC_MESSAGES.get(kind)
    if template is None:
        return "Niepoprawna wartość."
    if "expected" in ctx:
        ctx = {**ctx, "expected": str(ctx["expected"]).replace(" or ", ", ")}
    try:
        return template.format(**ctx)
    except (KeyError, IndexError):
        return "Niepoprawna wartość."


def validation_error_callback(e: ValidationError) -> Response:
    """Odpowiedź 422 dla błędów walidacji flask-openapi3 (jak ``ErrorResponse``)."""
    errors = [
        FieldError(
            field=".".join(str(part) for part in err["loc"]) or "body",
            message=translate_pydantic_error(err),
        )
        for err in e.errors()
    ]
    return error_response(422, errors=errors)


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def handle_api_error(e: ApiError) -> Response:
        return error_response(e.status_code, e.message, e.errors)

    @app.errorhandler(FileValidationError)
    def handle_file_error(e: FileValidationError) -> Response:
        return error_response(
            e.status_code, e.message, [FieldError(field="file", message=e.message)]
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(e: HTTPException) -> Response:
        # Gotowa odpowiedź (np. z abort(response)) idzie bez zmian.
        if e.response is not None:
            return e.response
        # Przy nieobsłużonym wyjątku (500) Flask sam zapisuje go w logu,
        # a klient dostaje tylko ogólny komunikat.
        status = e.code or 500
        response = error_response(status)
        # Zachowaj nagłówki, np. Allow przy 405 i Retry-After przy 429.
        for name, value in e.get_headers():
            if name.lower() not in ("content-type", "content-length"):
                response.headers[name] = value
        return response
