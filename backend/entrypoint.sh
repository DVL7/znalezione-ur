#!/bin/sh
set -eu

alembic upgrade head
flask --app wsgi seed

exec "$@"
