"""Punkt wejścia: `flask run` (z katalogu backend/) i później gunicorn `wsgi:app`."""

from app import create_app

app = create_app()
