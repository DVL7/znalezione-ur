"""Modele SQLAlchemy (dziedziczą po ``app.db.Base``).

Każdy nowy moduł z modelami importujemy tutaj, żeby Alembic (autogenerate)
i testy (``create_all``) widziały wszystkie tabele. Tabele dochodzą w T06.
"""
