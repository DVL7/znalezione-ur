# Zasady pracy

## Środowisko

```bash
python3.13 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r backend/requirements-dev.txt
cp .env.example .env
```

Komendy backendu (`flask`, `pytest`, `alembic`, `ruff`) uruchamiamy z katalogu `backend/`.

## Gałęzie

- `main` jest chroniony: zmiany tylko przez pull request z jedną recenzją.
- Jedna gałąź na zadanie: `typ/tNN-krotki-opis`, np. `feat/t03-szkielet-backendu`, `fix/t12-walidacja-dat`.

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

- Małe i dotyczące jednego zadania.
- W opisie `Closes #NN`, żeby issue zamknęło się po scaleniu.
- Przed recenzją: `ruff check`, `ruff format` i `pytest` przechodzą lokalnie.
- Scalanie przez *Squash and merge*, po scaleniu gałąź jest usuwana.

## Zasady projektu

- Sekrety tylko w `.env`, nigdy w repozytorium.
- Komunikaty po polsku; kod, tabele i endpointy po angielsku.
- Żadnej logiki w bazie: bez procedur, funkcji i wyzwalaczy.
- Walidacja backendu musi być kompletna bez walidacji frontendu.
