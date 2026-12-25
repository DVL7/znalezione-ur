"""Seed podstawowy: słowniki, ustawienia i konta demo (T06).

Uruchomienie: ``flask --app wsgi seed`` (w Dockerze robi to entrypoint).
Seed można puszczać wiele razy: punkty odbioru, kategorie i konta dodaje tylko
do pustej tabeli, więc nie cofa zmian administratora (zmienionych nazw,
usuniętych pozycji). Z ustawień dodaje tylko brakujące klucze.
Duży seed z setkami przedmiotów, zgłoszeń i roszczeń dochodzi w T28.
"""

from dataclasses import dataclass, field

import click
from flask import Flask
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Base, get_session
from app.models import Category, PickupPoint, Role, Setting, User
from app.services.passwords import hash_password

# Hasło wszystkich kont demo (opisane w README). Tylko do pokazu.
DEMO_PASSWORD = "Demo1234!"

PICKUP_POINTS = [
    {
        "name": "Biuro rzeczy znalezionych A0",
        "building": "A0",
        "opening_hours": "pon.–pt. 8:00–15:00",
    },
    {
        "name": "Portiernia D1",
        "building": "D1",
        "opening_hours": "pon.–pt. 7:00–20:00, sob. 8:00–14:00",
    },
    {
        "name": "Portiernia Kampus Zalesie",
        "building": "Zalesie, budynek główny",
        "opening_hours": "pon.–pt. 7:30–16:00",
    },
]


def _q(*questions: str) -> list[dict[str, str]]:
    return [{"question": q} for q in questions]


CATEGORIES = [
    {
        "name": "Telefony",
        "question_templates": _q(
            "Jakiej marki i jakiego koloru jest telefon?",
            "Jak wygląda etui (kolor, wzór, naklejki)?",
            "Co jest ustawione jako tapeta ekranu blokady?",
            "Czy ekran albo obudowa mają pęknięcia lub rysy? Gdzie?",
        ),
    },
    {
        "name": "Portfele i etui na karty",
        "question_templates": _q(
            "Jakiego koloru i z jakiego materiału jest portfel?",
            "Jakie karty lub dokumenty były w środku?",
            "Ile mniej więcej pieniędzy było w portfelu?",
            "Czy portfel ma jakieś charakterystyczne zniszczenia lub ozdoby?",
        ),
    },
    {
        "name": "Klucze",
        "question_templates": _q(
            "Ile kluczy jest w pęku?",
            "Jakie breloki lub zawieszki są przy kluczach?",
            "Czy przy kluczach jest pilot, karta albo chip? Jakiego koloru?",
        ),
    },
    {
        "name": "Dokumenty i legitymacje",
        "question_templates": _q(
            "Jakie imię i nazwisko jest na dokumencie?",
            "Na jakim wydziale lub kierunku studiujesz (dla legitymacji)?",
            "Czy dokument był w etui? Jak ono wygląda?",
        ),
    },
    {
        "name": "Słuchawki i elektronika",
        "question_templates": _q(
            "Jakiej marki i jakiego modelu jest urządzenie?",
            "Jakiego koloru jest urządzenie i etui lub pudełko?",
            "Czy urządzenie ma naklejki, grawer albo inne oznaczenia?",
            "Pod jaką nazwą urządzenie widać w Bluetooth?",
        ),
    },
    {
        "name": "Laptopy i tablety",
        "question_templates": _q(
            "Jakiej marki i jakiego koloru jest urządzenie?",
            "Jakie naklejki lub oznaczenia są na obudowie?",
            "Jak nazywa się konto użytkownika widoczne na ekranie logowania?",
            "Czy urządzenie było w pokrowcu? Jak on wygląda?",
        ),
    },
    {
        "name": "Torby i plecaki",
        "question_templates": _q(
            "Jakiej marki i jakiego koloru jest torba lub plecak?",
            "Co było w środku?",
            "Czy są przypinki, breloki albo naszywki? Jakie?",
        ),
    },
    {
        "name": "Odzież",
        "question_templates": _q(
            "Jaki to rodzaj odzieży, jaki kolor i rozmiar?",
            "Jakiej marki jest ubranie?",
            "Co było w kieszeniach?",
            "Czy ubranie ma plamy, łaty albo inne znaki szczególne?",
        ),
    },
    {
        "name": "Biżuteria i zegarki",
        "question_templates": _q(
            "Z jakiego materiału i w jakim kolorze jest przedmiot?",
            "Czy jest grawer? Co jest na nim napisane?",
            "Jak wygląda zapięcie, kamień albo tarcza?",
        ),
    },
    {
        "name": "Okulary",
        "question_templates": _q(
            "Jakiego koloru i kształtu są oprawki?",
            "Czy to okulary korekcyjne czy przeciwsłoneczne?",
            "Jak wygląda etui?",
        ),
    },
    {
        "name": "Książki i notatki",
        "question_templates": _q(
            "Jaki jest tytuł książki albo przedmiot notatek?",
            "Czy na okładce lub w środku jest podpis albo pieczątka?",
            "Co jest napisane albo narysowane na pierwszej stronie?",
        ),
    },
    {
        "name": "Butelki i kubki",
        "question_templates": _q(
            "Jakiej marki, jakiego koloru i jakiej pojemności jest butelka lub kubek?",
            "Jakie naklejki lub napisy są na niej?",
            "Czy są wgniecenia albo rysy? Gdzie?",
        ),
    },
    {
        "name": "Parasole",
        "question_templates": _q(
            "Jakiego koloru i wzoru jest parasol?",
            "Czy to parasol składany czy długi?",
            "Jak wygląda rączka?",
        ),
    },
    {
        "name": "Inne",
        "question_templates": _q(
            "Opisz dokładnie przedmiot: kolor, materiał, rozmiar.",
            "Jakie znaki szczególne ma przedmiot?",
            "Gdzie i kiedy mniej więcej go zgubiłeś?",
        ),
    },
]

# Klucz pickup_point odnosi się do PICKUP_POINTS[].name.
DEMO_USERS = [
    {
        "email": "admin@znalezione.local",
        "first_name": "Adam",
        "last_name": "Administracyjny",
        "role": Role.ADMIN,
    },
    {
        "email": "pracownik1@znalezione.local",
        "first_name": "Paulina",
        "last_name": "Portierska",
        "role": Role.STAFF,
        "pickup_point": "Biuro rzeczy znalezionych A0",
    },
    {
        "email": "pracownik2@znalezione.local",
        "first_name": "Piotr",
        "last_name": "Przechowalski",
        "role": Role.STAFF,
        "pickup_point": "Portiernia D1",
    },
    {
        "email": "student1@znalezione.local",
        "first_name": "Ola",
        "last_name": "Zgubska",
        "role": Role.USER,
    },
    {
        "email": "student2@znalezione.local",
        "first_name": "Kuba",
        "last_name": "Szukalski",
        "role": Role.USER,
    },
    {
        "email": "student3@znalezione.local",
        "first_name": "Ewa",
        "last_name": "Odnalezińska",
        "role": Role.USER,
    },
]

# Wartości domyślne ustawień z panelu admina (T11 może je zmieniać).
SETTINGS = {
    "photo_retention_days": 90,
    "max_active_claims": 3,
    "max_report_edits_per_day": 3,
    "transfer_after_days": 30,
    "deadline_warning_days": 5,
    "match_weights": {"fulltext": 0.4, "embedding": 0.4, "features": 0.2},
}


@dataclass
class SeedResult:
    created: dict[str, int] = field(default_factory=dict)

    def add(self, name: str) -> None:
        self.created[name] = self.created.get(name, 0) + 1

    def summary(self) -> str:
        if not self.created:
            return "Seed: nic do dodania, wszystko już jest w bazie."
        parts = ", ".join(f"{name}: {n}" for name, n in self.created.items())
        return f"Seed: dodano {parts}."


def _is_empty(session: Session, model: type[Base]) -> bool:
    return session.scalar(select(model).limit(1)) is None


def seed_basic(session: Session) -> SeedResult:
    result = SeedResult()

    if _is_empty(session, PickupPoint):
        for data in PICKUP_POINTS:
            session.add(PickupPoint(**data))
            result.add("punkty odbioru")

    if _is_empty(session, Category):
        for data in CATEGORIES:
            session.add(Category(**data))
            result.add("kategorie")

    # Klucze ustawień są stałe (admin zmienia tylko wartości), więc brakujący
    # klucz to nowe ustawienie z kolejnej wersji aplikacji.
    existing = set(session.scalars(select(Setting.key)))
    for key, value in SETTINGS.items():
        if key not in existing:
            session.add(Setting(key=key, value=value))
            result.add("ustawienia")

    session.flush()

    if _is_empty(session, User):
        points = {p.name: p.id for p in session.scalars(select(PickupPoint))}
        for data in DEMO_USERS:
            session.add(
                User(
                    email=data["email"],
                    first_name=data["first_name"],
                    last_name=data["last_name"],
                    role=data["role"],
                    password_hash=hash_password(DEMO_PASSWORD),
                    pickup_point_id=points.get(data.get("pickup_point")),
                )
            )
            result.add("konta demo")

    session.commit()
    return result


def register_cli(app: Flask) -> None:
    @app.cli.command("seed")
    def seed_command() -> None:
        """Wypełnia puste słowniki, ustawienia i konta demo."""
        click.echo(seed_basic(get_session()).summary())
