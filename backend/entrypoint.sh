#!/bin/sh
set -eu

alembic upgrade head
flask --app wsgi seed

# Aplikacja nie potrzebuje hasła właściciela tabel.
unset MIGRATION_DATABASE_URL

exec "$@"
