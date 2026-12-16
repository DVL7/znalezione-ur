# Zasady pracy

## Środowisko

```bash
python3.13 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r backend/requirements-dev.txt
cp .env.example .env
```

W `.env` uzupełnij `SECRET_KEY` i `JWT_SECRET_KEY` losowymi ciągami. Każdy generujesz osobno tą komendą (przy aktywnym venv działa tak samo na macOS, Linuksie i Windowsie):

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
# python3 (macOS, Linux) albo py (Windows)
```

Komendy backendu (`flask`, `pytest`, `alembic`, `ruff`) uruchamiamy z katalogu `backend/`.

Do testów potrzebna jest osobna baza z `TEST_DATABASE_URL` (testy czyszczą jej tabele). Zależności przypinamy dokładnie (`==`), żeby wszędzie działały te same wersje.

## Struktura backendu

| Gdzie | Co |
| --- | --- |
| `app/api/` | Endpointy (blueprinty `system`, `public`, `auth`, `me`, `staff`, `admin`). Endpoint przyjmuje dane, woła serwis i zwraca schemat. |
| `app/services/` | Logika biznesowa. Serwis dostaje sesję (`get_session()` z endpointu) i robi `commit()` po zmianach. |
| `app/schemas/` | Schematy Pydantic: wejście i osobne wyjście dla każdej roli. |
| `app/models/` | Modele SQLAlchemy (`app.db.Base`); nowy moduł importujemy w `app/models/__init__.py`. |
| `app/errors.py` | Wspólny format błędów `{status, message, errors}`. Serwis zgłasza np. `raise ConflictError("...")`. |
| `app/listing.py` | SFWP dla list: `ListQuery`, `Page`, `paginate()` (przykład niżej). |

Lista z SFWP (`?q=&sort=&order=&page=&per_page=` i filtry zasobu):

```python
# schemas
class PointQuery(ListQuery):
    sort: Literal["name", "building"] | None = None
    building: str | None = None

class PointPage(Page[PointOut]):
    pass

# services
def list_points(session, query):
    stmt = select(PickupPoint)
    if query.building:
        stmt = stmt.where(PickupPoint.building == query.building)
    return paginate(
        session, stmt, query,
        sort_fields={"name": PickupPoint.name, "building": PickupPoint.building},
        default_sort="name",
        tiebreaker=PickupPoint.id,
        search=lambda q: ilike_any(q, PickupPoint.name, PickupPoint.building),
    )

# api
@bp.get("/pickup-points", responses={200: PointPage})
def get_points(query: PointQuery):
    result = list_points(get_session(), query)
    return PointPage.model_validate(result, from_attributes=True).model_dump()
```

Swagger: `flask run` i `http://localhost:5000/api/docs/swagger` (na macOS port 5000 zajmuje AirPlay, wtedy `flask run --port 5001`). Komunikaty dla użytkownika piszemy po polsku, także w walidatorach (`raise ValueError("...")`).

## Gałęzie

- `main` jest chroniony: zmiany tylko przez pull request z jedną recenzją.
- Nazwa gałęzi: `typ/tNN-krotki-opis`, np. `feat/t03-szkielet-backendu`, `feat/t03-app-factory`.
- Zadanie można zrobić jednym PR-em albo kilkoma mniejszymi (np. gdy inni potrzebują jednego punktu wcześniej).

## Commity

Format: `typ: opis` po angielsku, w trybie rozkazującym, np. `feat: add item search endpoint`.

| Typ | Kiedy |
| --- | --- |
| `feat` | nowa funkcja |
| `fix` | poprawka błędu |
| `docs` | dokumentacja |
| `test` | testy |
| `chore` | konfiguracja, zależności, porządki |
| `refactor` | zmiana kodu bez zmiany działania |

## Pull requesty

- W opisie numer issue zadania:
  - `Refs #NN`, gdy PR robi część zadania; po scaleniu odhacz punkty w issue,
  - `Closes #NN`, gdy PR kończy zadanie; po scaleniu issue zamknie się samo.
- Dłuższą pracę można od początku pokazywać jako Draft PR.
- Przed recenzją: `ruff check`, `ruff format` i `pytest` przechodzą lokalnie.
- Scalanie przez *Squash and merge*, po scaleniu gałąź jest usuwana.

## Zasady projektu

- Sekrety tylko w `.env`, nigdy w repozytorium.
- Komunikaty po polsku; kod, tabele i endpointy po angielsku.
- Żadnej logiki w bazie: bez procedur, funkcji i wyzwalaczy.
- Walidacja backendu musi być kompletna bez walidacji frontendu.
