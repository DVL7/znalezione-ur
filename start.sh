#!/bin/sh
set -eu
cd "$(dirname "$0")"

if [ ! -f .env ]; then
    echo "Brak pliku .env. Skopiuj .env.example jako .env i uzupełnij."
    exit 1
fi

[ -d venv ] || python3 -m venv venv
. venv/bin/activate
python -m pip install -q -r backend/requirements.txt

cd backend
alembic upgrade head
flask --app wsgi seed
echo "Swagger: http://localhost:5001/api/docs/swagger (Ctrl+C kończy)"
exec flask --app wsgi run --port 5001
