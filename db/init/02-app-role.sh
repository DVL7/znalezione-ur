#!/bin/sh
# Rola, którą łączy się aplikacja. Tabele należą do POSTGRES_USER (migracje),
# a uprawnienia tej roli nadaje alembic upgrade (backend/app/db_roles.py).
set -eu

psql -v ON_ERROR_STOP=1 \
    --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
    -v app_user="$APP_DB_USER" -v app_password="$APP_DB_PASSWORD" \
    -v db="$POSTGRES_DB" <<'SQL'
CREATE ROLE :"app_user" LOGIN PASSWORD :'app_password';
GRANT CONNECT ON DATABASE :"db" TO :"app_user";
SQL
