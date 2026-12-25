# ZnalezioneUR — specyfikacja

Założenia systemu: role, przepływy, model danych, API, bezpieczeństwo i moduł AI. Zmiany w założeniach wprowadzamy przez pull request do tego pliku. Oznaczenie **[do ustalenia]** to sprawa jeszcze otwarta (issue z etykietą `do-decyzji`).

SFWP oznacza sortowanie, filtrowanie, wyszukiwanie i paginację.

## 1. W skrócie

Od 19.05.2026 (nowelizacja ustawy o rzeczach znalezionych, Dz.U. 2026 poz. 184) zarządca budynku publicznego przechowuje znalezioną rzecz 30 dni i ogłasza ją na swojej stronie internetowej. Uczelnia nie ma do tego żadnego systemu.

ZnalezioneUR to SPA i REST API, w których:
- pracownik rejestruje znalezisko (AI podpowiada cechy ze zdjęcia),
- powstaje publiczne ogłoszenie, a cechy rozpoznawcze zostają tajne,
- użytkownik zgłasza zgubę i dostaje propozycje pasujących ogłoszeń,
- użytkownik składa roszczenie i odpowiada na pytania kontrolne (maks. 2 próby),
- pracownik rozpatruje roszczenie, wydaje przedmiot albo po 30 dniach przekazuje go staroście,
- administrator nadzoruje: konta, słowniki, log audytu, raporty i statystyki.

**Główna zasada:** każdy przedmiot ma część publiczną i tajną. Część tajna (cechy rozpoznawcze, zdjęcia, pytania kontrolne z odpowiedziami) nigdy nie opuszcza API dla gościa ani użytkownika.

Transakcją w systemie jest **roszczenie (`claims`) zakończone wydaniem (`handovers`)**.

## 2. Role

| Rola | Widzi | Może |
| --- | --- | --- |
| Gość | Ogłoszenia: kategoria, opis publiczny, data i budynek, punkt odbioru | Przeglądać z SFWP, rejestrować się, resetować hasło |
| Użytkownik | To co gość oraz swoje zgłoszenia zgub, propozycje dopasowań i roszczenia | CRUD swoich zgłoszeń zgub (ze zdjęciem), roszczenia (2 próby), wycofanie, profil, TOTP |
| Pracownik (`staff`) | Pełne dane przedmiotów (z tajnymi i zdjęciami), kolejkę roszczeń, terminy | CRUD znalezisk, pytania kontrolne, decyzje o roszczeniach, wydania, przekazania staroście |
| Administrator | Wszystko w trybie odczytu, log audytu, raporty, statystyki | CRUD użytkowników i ról, punktów odbioru, kategorii, ustawień; **nie** rozpatruje roszczeń i nie wydaje przedmiotów (rozdział obowiązków) |

## 3. Przepływy

**A. Rejestracja znaleziska (pracownik).** Zdjęcie → `POST /api/staff/items/extract` → model wizyjny zwraca JSON zgodny ze schematem → formularz z podświetlonymi polami `null` i **tagami** do poprawy → 3–5 pytań kontrolnych (LLM lub szablon kategorii) → zapis. Rusza licznik `transfer_deadline = found_at + 30 dni`. Nowe znalezisko jest porównywane z otwartymi zgłoszeniami zgub i zapisywane w `match_suggestions`. Autorzy zgłoszeń widzą nowe propozycje na stronie swojego zgłoszenia; aplikacja nie wysyła powiadomień.

**B. Zgłoszenie zguby (użytkownik).** Opis, przedział dat i budynek, opcjonalne zdjęcie. Po zapisie widać do 5 dopasowanych ogłoszeń **bez wyników liczbowych**. Zgłoszenie można zapisać maks. 3 razy na dobę (ochrona przed odgadywaniem cech przez kolejne edycje).

**C. Roszczenie (transakcja).** Możliwe tylko dla przedmiotu z **co najmniej 3 zatwierdzonymi pytaniami kontrolnymi**. „To moje” → odpowiedzi tekstowe na pytania → podsumowanie z własnymi odpowiedziami, bez informacji o trafności → wysłanie → automatyczna podpowiedź zgodności widoczna tylko dla pracownika → decyzja człowieka.

Reguły roszczeń:
1. Maks. 2 próby na parę (użytkownik, przedmiot).
2. Próba 2 złożona przed decyzją o próbie 1 → próba 1 dostaje status `superseded` i liczy się do limitu.
3. Po odrzuceniu próby 1 można złożyć próbę 2; pracownik widzi historię.
4. Dwa odrzucenia blokują roszczenia do tego przedmiotu w aplikacji.
5. Powód odrzucenia jest wewnętrzny; użytkownik widzi ogólny komunikat.
6. Wydanie przedmiotu zamyka pozostałe roszczenia (`closed`).
7. Limit aktywnych roszczeń na użytkownika: 3 **[do ustalenia]**.
8. Wycofanie przez użytkownika: status `withdrawn`, liczy się do limitu.

**D. Wydanie albo przekazanie staroście (pracownik).** Wydanie jest możliwe tylko po zaakceptowanym roszczeniu. Pracownik potwierdza sprawdzenie dokumentu tożsamości, ale **nie zapisuje jego numeru**. Przedmioty, którym zostało 5 dni lub mniej do terminu, są wyróżnione na liście pracownika. Po terminie pracownik oznacza przekazanie staroście. Stan „po terminie” to widok, a nie osobny status. Terminy kontroluje aplikacja (Python), a nie baza danych.

## 4. Konta i bezpieczeństwo

### JWT
- `flask-jwt-extended`. **Access token** ważny 15 min, wysyłany w `Authorization: Bearer`, co działa też w Swaggerze.
- **Refresh token** ważny 7 dni, w ciasteczku HttpOnly, `SameSite=Strict`, `path=/api/auth/refresh`, z ochroną CSRF tylko dla tego endpointu (wbudowaną w flask-jwt-extended) **[do ustalenia]**. Front trzyma access token w pamięci i odświeża go po 401.
- Wylogowanie i zmiana hasła unieważniają tokeny: tabela `token_blocklist` po `jti`.
- Rola zapisana w claims tokenu i **dodatkowo** sprawdzana w bazie dla operacji wrażliwych. Konto zablokowane przez administratora traci dostęp przy następnym żądaniu.

### TOTP
1. Panel użytkownika → „Włącz TOTP” → `POST /api/me/totp/setup` zwraca secret i URI `otpauth://`. Secret jest przechowywany jako *pending*.
2. QR **generowany lokalnie** (biblioteka `qrcode` w backendzie albo `qrcode.react` we froncie). Nie korzystamy z zewnętrznych generatorów QR, bo wysłanie tam sekretu to wyciek.
3. `POST /api/me/totp/confirm {code}` → dopiero teraz `totp_enabled = true`.
4. Logowanie: `POST /api/auth/login` przy włączonym TOTP zwraca `{totp_required: true, mfa_token}` (krótki JWT, ważny 5 min, ze scope `mfa`) → `POST /api/auth/login/totp {mfa_token, code}` → tokeny.
5. Wyłączenie TOTP wymaga hasła i aktualnego kodu. Biblioteka: `pyotp`.

### Reset hasła
`POST /api/auth/password/forgot {email}` zawsze zwraca 202 (nie zdradza, czy konto istnieje) → jednorazowy token (w bazie przechowywany jako hash, ważny 30 min) wysłany e-mailem → `POST /api/auth/password/reset {token, new_password}`. W trybie deweloperskim i w Dockerze poczta trafia do **Mailpit**.

### Pozostałe
- Hasła: argon2 (`argon2-cffi`). Limit żądań: Flask-Limiter (logowanie, TOTP, roszczenia, zgłoszenia).
- Kontrola ról na całych blueprintach: `/api/staff/*`, `/api/admin/*`, a do tego sprawdzanie właściciela zasobu (`/api/me/*`, roszczenia, zgłoszenia).
- Osobne schematy odpowiedzi dla każdej roli. Automatyczny test pilnuje, że odpowiedzi publiczne i użytkownika nie zawierają pól tajnych.
- Walidacja backendu jest kompletna sama w sobie i nie zakłada walidacji we froncie.
- Pliki: walidacja typu i rozmiaru, usuwanie EXIF (Pillow), losowe nazwy, wydawanie wyłącznie przez backend z kontrolą uprawnień.
- `audit_log` tylko do dopisywania: rola bazy aplikacji ma tylko `INSERT, SELECT` (zwykły `GRANT`).
- W bazie nie ma procedur, funkcji ani wyzwalaczy; cała logika (statusy, terminy, audyt) jest w Pythonie.

## 5. Model danych (szkic)

| Tabela | Najważniejsze kolumny |
| --- | --- |
| `users` | id, email, password_hash, first_name, last_name, role (`user`/`staff`/`admin`), is_active, totp_secret, totp_enabled, pickup_point_id (dla pracownika), avatar_path, theme_pref, created_at |
| `token_blocklist` | jti, user_id, revoked_at, expires_at |
| `password_reset_tokens` | id, user_id, token_hash, expires_at, used_at |
| `pickup_points` | id, name, building, opening_hours, is_active |
| `categories` | id, name, question_templates (jsonb), is_active |
| `found_items` | id, inventory_no, category_id, pickup_point_id, public_title, public_description, found_at, found_building, status, registered_by, transfer_deadline, search_tsv (kolumna generowana), embedding (opcjonalnie), created_at, updated_at |
| `item_secrets` | item_id, color, brand, model, distinctive_marks, tags (text[]), extracted_raw (jsonb) |
| `item_photos` | id, item_id, path, width, height, uploaded_by, created_at |
| `control_questions` | id, item_id, question, expected_answer, accepted_variants, source (`llm`/`template`/`manual`), approved, created_at |
| `lost_reports` | id, user_id, title, description, category_id, lost_from, lost_to, building, photo_path, status, edits_today, edits_date (dzień, którego dotyczy licznik), embedding, created_at, updated_at |
| `match_suggestions` | report_id, item_id, score, created_at, dismissed |
| `claims` | id, item_id, user_id, attempt_no (1–2), status (`submitted`/`superseded`/`rejected`/`accepted`/`withdrawn`/`closed`), submitted_at, reviewed_by, reviewed_at, internal_note. UNIQUE(item_id, user_id, attempt_no); najwyżej jedno `accepted` na przedmiot |
| `claim_answers` | claim_id, question_id, answer_text, auto_score |
| `handovers` | id, item_id, type (`owner`/`starosta`), claim_id (dla `owner`, roszczenie do tego samego przedmiotu), handled_by, handled_at, id_document_checked (bool), notes |
| `audit_log` | id, actor_id, action, entity, entity_id, at, details (jsonb) |
| `settings` | key, value (retencja zdjęć, limity, wagi dopasowania) |

Daty jako `timestamptz` albo `date`. Statusy przedmiotu: `published` → `in_verification` (jest zaakceptowane roszczenie) → `handed_over` albo `transferred`.

Wyszukiwanie: `search_tsv` jako `GENERATED ALWAYS AS (to_tsvector(...)) STORED`, czyli wbudowana funkcja bez własnego kodu w bazie **[do ustalenia]**. Konfiguracja słownika `polish` zależy od wersji PostgreSQL.

## 6. REST API (szkic)

Prefiksy: `/api/auth`, `/api/me`, publiczne `/api/items`, `/api/staff`, `/api/admin`. Wszystkie listy mają SFWP: `?q=&sort=&order=&page=&per_page=` plus filtry. Odpowiedź listy: `{items, page, per_page, total}`.

| Endpoint | Rola |
| --- | --- |
| `POST /api/auth/register`, `/login`, `/login/totp`, `/refresh`, `/logout` | wszyscy |
| `POST /api/auth/password/forgot`, `/password/reset` | gość |
| `GET/PATCH /api/me`, `PUT /api/me/password`, `POST/DELETE /api/me/avatar` | zalogowany |
| `POST /api/me/totp/setup`, `/confirm`, `DELETE /api/me/totp` | zalogowany |
| `GET /api/items`, `GET /api/items/{id}` | wszyscy (tylko pola publiczne) |
| `GET /api/categories`, `GET /api/pickup-points` | wszyscy |
| `GET/POST /api/me/lost-reports`, `GET/PATCH/DELETE /api/me/lost-reports/{id}`, `GET …/{id}/matches` | użytkownik (właściciel) |
| `GET /api/items/{id}/questions`, `POST /api/items/{id}/claims` | użytkownik |
| `GET /api/me/claims`, `DELETE /api/me/claims/{id}` (wycofanie) | użytkownik |
| `POST /api/staff/items/extract` | pracownik |
| `GET/POST /api/staff/items`, `GET/PATCH/DELETE /api/staff/items/{id}` | pracownik |
| `GET/POST /api/staff/items/{id}/photos`, `DELETE …/photos/{pid}` | pracownik (zasób zagnieżdżony) |
| `GET/POST/PATCH/DELETE /api/staff/items/{id}/questions[/{qid}]`, `POST …/questions/generate` | pracownik |
| `GET /api/staff/claims`, `POST /api/staff/claims/{id}/decision` | pracownik |
| `POST /api/staff/items/{id}/handover` | pracownik |
| `GET /api/staff/lost-reports` (z dopasowaniami) | pracownik |
| `GET/POST/PATCH/DELETE /api/admin/users[/{id}]` | admin |
| `GET/POST/PATCH/DELETE /api/admin/pickup-points`, `/categories` | admin |
| `GET/PUT /api/admin/settings` | admin |
| `GET /api/admin/audit`, `/reports/{name}`, `/reports/{name}.csv`, `/stats` | admin |

Kody: 200/201/204, 400/422 (walidacja), 401, 403, 404, 409 (konflikt stanu, np. trzecia próba), 429. Walidacja i dokumentacja: **flask-openapi3** (schematy Pydantic v2, OpenAPI 3, Swagger UI pod `/api/docs`). Logika biznesowa jest w warstwie serwisów, nie w endpointach.

## 7. Front (React + TypeScript, Vite)

Trasy: `/`, `/items/:id`, `/login`, `/register`, `/forgot`, `/reset`, `/me/*`, `/staff/*`, `/admin/*`, widoki błędów `/401`, `/403`, `/404`, `/500`.

Założenia interfejsu:
- SFWP po stronie frontu dla zasobów „średnio licznych” (np. kategorie, punkty odbioru, moje roszczenia),
- kontrolki inne niż przyciski i pola tekstowe: wybór daty i zakresu dat, przełączniki, listy wyboru,
- wykresy w panelu administratora (biblioteka **[do ustalenia]**),
- wskaźnik ładowania i blokada przycisków w trakcie operacji,
- motyw jasny i ciemny z przełącznikiem,
- obrazki w oryginalnych proporcjach (`object-fit: contain`, bez przycinania),
- walidacja frontu z przełącznikiem `novalidate` (np. zmienna `VITE_DEMO_NOVALIDATE`),
- komunikaty dla użytkownika po polsku.

## 8. Moduł AI

- Ekstrakcja cech ze zdjęcia: model wizyjny przez **llama.cpp** (`llama-server`, np. Qwen3-VL 2B/4B w GGUF), wymuszony schemat JSON z Pydantic, pola zamknięte jako enum, `null` zamiast zgadywania. Model generuje opis publiczny, opis tajny i **tagi**. Na Macu llama.cpp działa natywnie (Metal), a kontenery łączą się przez `host.docker.internal`.
- Pytania kontrolne: z LLM, a gdy model nie działa, z szablonów kategorii.
- Dopasowanie warstwowe: (1) filtry i wyszukiwanie pełnotekstowe, (2) embeddingi (mmlw-roberta-base i pgvector), (3) porównanie cech.
- Douczanie: zbiór ok. 150 oznaczonych zdjęć ze stałym podziałem train/test; trzy warianty mierzone tą samą miarą: model bazowy, przykłady w prompcie, model po douczeniu (LoRA, np. MLX-VLM, potem konwersja do GGUF). Procedura i wyniki (także brak poprawy) trafiają do raportu w `docs/`.
- Pomiar: trafność kategorii, koloru, marki i tagów; Recall@5 i MRR dla kolejnych warstw (wagi dobierane na połowie danych, wynik na drugiej); czas rejestracji ręcznie i z AI.
- Przełącznik modułu AI: aplikacja działa w pełni bez niego, a atrapa serwisu zwraca przykładowy JSON.

## 9. Infrastruktura

Docker Compose, start jedną komendą: `db` (PostgreSQL 19 z pgvector; plan B: 18 z hunspellem), `api` (Flask, gunicorn), `web` (nginx z buildem Reacta, proxy `/api`), `ai` (serwis AI i embeddingi; llama.cpp na hoście albo atrapa), `mailpit`. Do tego `start.bat`/`start.sh` do uruchomienia natywnego. Seedery tworzą dużo rekordów: setki przedmiotów, zgłoszeń i roszczeń. Konta demo są w Readme. Sekrety tylko w `.env` (w repozytorium jest `.env.example`).
