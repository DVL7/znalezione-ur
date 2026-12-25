# ZnalezioneUR

## Uruchomienie

Skopiuj `.env.example` jako `.env` i uzupełnij:

- `SECRET_KEY` i `JWT_SECRET_KEY`: dwa różne losowe ciągi, co najmniej 32 znaki,
- `POSTGRES_PASSWORD` i `APP_DB_PASSWORD`: dwa dowolne hasła z liter i cyfr (tylko dla Dockera).

`POSTGRES_PASSWORD` ma właściciel tabel, którym idą migracje. `APP_DB_PASSWORD` ma rola `znalezione_app`, którą łączy się aplikacja. Ta rola nie może zmieniać ani usuwać wpisów w `audit_log`. Uprawnienia nadaje każde `alembic upgrade head`, więc `MIGRATION_DATABASE_URL` można dopisać także później.

### Docker

```bash
docker compose up --build
```

- aplikacja: http://localhost:8000
- Swagger: http://localhost:8000/api/docs/swagger
- poczta (Mailpit): http://localhost:8025

Przy starcie kontener `api` uruchamia migracje i seed. Rolę `znalezione_app` baza tworzy tylko przy pustym wolumenie. Jeśli baza w Dockerze powstała przed T06, usuń ją raz: `docker compose down -v` (kasuje dane z bazy).

### Bez Dockera

Wymagane: Python 3.11+ i PostgreSQL 19 z pgvector.

```bash
psql -U postgres -f db/native-setup.sql   # tylko za pierwszym razem
./start.sh                                # Windows: start.bat
```

- Swagger: http://localhost:5001/api/docs/swagger

## Konta demo

Tworzy je seed (`flask --app wsgi seed` w `backend/`; w Dockerze i w `start.sh`/`start.bat` uruchamia się sam). Hasło każdego konta: `Demo1234!`.

| E-mail | Rola |
| --- | --- |
| `admin@znalezione.local` | administrator |
| `pracownik1@znalezione.local` | pracownik (Biuro rzeczy znalezionych A0) |
| `pracownik2@znalezione.local` | pracownik (Portiernia D1) |
| `student1@znalezione.local` | użytkownik |
| `student2@znalezione.local` | użytkownik |
| `student3@znalezione.local` | użytkownik |

Seed dodaje też punkty odbioru, kategorie z szablonami pytań kontrolnych i domyślne ustawienia. Można go uruchamiać wiele razy: punkty, kategorie i konta dodaje tylko do pustej tabeli, więc nie cofa zmian administratora, a z ustawień dodaje tylko brakujące.
