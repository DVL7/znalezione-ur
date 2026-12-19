# ZnalezioneUR

## Uruchomienie

Skopiuj `.env.example` jako `.env` i uzupełnij:

- `SECRET_KEY` i `JWT_SECRET_KEY`: dwa różne losowe ciągi, co najmniej 32 znaki,
- `POSTGRES_PASSWORD`: dowolne hasło z liter i cyfr (tylko dla Dockera).

### Docker

```bash
docker compose up --build
```

- aplikacja: http://localhost:8000
- Swagger: http://localhost:8000/api/docs/swagger
- poczta (Mailpit): http://localhost:8025

### Bez Dockera

Wymagane: Python 3.11+ i PostgreSQL 19 z pgvector.

```bash
psql -U postgres -f db/native-setup.sql   # tylko za pierwszym razem
./start.sh                                # Windows: start.bat
```

- Swagger: http://localhost:5001/api/docs/swagger
