from flask import Flask, Request, Response, make_response, request

_ALLOW_HEADERS = "Authorization, Content-Type, X-CSRF-TOKEN, Accept"
_ALLOW_METHODS = "GET, POST, PATCH, PUT, DELETE, OPTIONS"


def register_cors(app: Flask, frontend_url: str) -> None:
    """Pozwala przeglądarce wołać API z adresu frontu, gdy nie idzie przez proxy.

    Ciasteczko odświeżania i tak działa tylko na tym samym originie (proxy Vite
    albo nginx). Ten nagłówek jest zapasem dla żądań z ``Authorization``.
    """
    origin = frontend_url.rstrip("/")

    def _apply(response: Response) -> None:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Access-Control-Allow-Headers"] = _ALLOW_HEADERS
        response.headers["Access-Control-Allow-Methods"] = _ALLOW_METHODS
        response.headers["Vary"] = "Origin"

    @app.before_request
    def cors_preflight():
        if request.method != "OPTIONS":
            return None
        if request.headers.get("Origin") != origin:
            return None
        response = make_response("", 204)
        response.headers["Access-Control-Max-Age"] = "600"
        _apply(response)
        return response

    @app.after_request
    def cors_headers(response: Response) -> Response:
        if request.headers.get("Origin") == origin:
            _apply(response)
        return response


def request_origin(req: Request | None = None) -> str | None:
    return (req or request).headers.get("Origin")
