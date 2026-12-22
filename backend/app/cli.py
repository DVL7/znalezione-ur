from datetime import date, timedelta

import click
from flask import Flask
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import Base, get_session
from app.models.catalog import Category, FoundItem, PickupPoint


def register_cli(app: Flask) -> None:
    @app.cli.command("seed-dev")
    def seed_dev() -> None:
        """Tworzy tabele i przykładowe dane (tylko do lokalnych testów)."""
        session = get_session()
        Base.metadata.create_all(session.get_bind())

        if session.scalar(select(func.count()).select_from(FoundItem)):
            click.echo("Dane już istnieją, pomijam seed.")
            return

        _seed_demo_data(session)
        session.commit()
        click.echo("Dodano przykładowe przedmioty.")


def _seed_demo_data(session: Session) -> None:
    today = date.today()
    electronics = Category(name="Elektronika")
    documents = Category(name="Dokumenty")
    clothing = Category(name="Odzież")
    keys = Category(name="Klucze")
    point = PickupPoint(
        name="Biuro Rzeczy Znalezionych",
        building="Budynek A, parter",
        opening_hours="pn–pt 8:00–15:00",
    )
    session.add_all([electronics, documents, clothing, keys, point])
    session.flush()

    demo = [
        ("ZR-0001", electronics, "Telefon Samsung", "Czarny, w czarnym etui", 2, "published"),
        ("ZR-0002", electronics, "Słuchawki bezprzewodowe", "Białe, w etui", 4, "published"),
        ("ZR-0003", documents, "Legitymacja studencka", "Na nazwisko studenta", 1, "published"),
        ("ZR-0004", keys, "Pęk kluczy", "Trzy klucze i brelok", 6, "published"),
        ("ZR-0005", clothing, "Kurtka zimowa", "Granatowa, rozmiar M", 9, "published"),
        ("ZR-0006", electronics, "Laptop w pokrowcu", "Przekazany staroście", 35, "transferred"),
    ]
    for inventory_no, category, title, description, days_ago, status in demo:
        found_at = today - timedelta(days=days_ago)
        session.add(
            FoundItem(
                inventory_no=inventory_no,
                category=category,
                pickup_point=point,
                public_title=title,
                public_description=description,
                found_at=found_at,
                found_building="Budynek A",
                status=status,
                transfer_deadline=found_at + timedelta(days=30),
            )
        )
