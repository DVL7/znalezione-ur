from sqlalchemy import func, select

from app.models import Category, PickupPoint, Role, Setting, User
from app.seed import (
    CATEGORIES,
    DEMO_PASSWORD,
    DEMO_USERS,
    PICKUP_POINTS,
    seed_basic,
)
from app.services.passwords import verify_password


def count(db_session, model):
    return db_session.scalar(select(func.count()).select_from(model))


def test_seed_creates_demo_accounts_and_dictionaries(db_session):
    seed_basic(db_session)

    users = {u.email: u for u in db_session.scalars(select(User))}
    assert set(users) == {u["email"] for u in DEMO_USERS}
    roles = [u.role for u in users.values()]
    assert roles.count(Role.ADMIN) == 1
    assert roles.count(Role.STAFF) == 2
    assert roles.count(Role.USER) >= 2
    assert all(verify_password(u.password_hash, DEMO_PASSWORD) for u in users.values())
    assert all(
        u.pickup_point_id is not None for u in users.values() if u.role is Role.STAFF
    )

    assert count(db_session, Category) == len(CATEGORIES)
    assert count(db_session, PickupPoint) >= 2
    assert db_session.get(Setting, "max_active_claims").value == 3


def test_every_category_has_at_least_three_question_templates(db_session):
    seed_basic(db_session)

    for category in db_session.scalars(select(Category)):
        assert len(category.question_templates) >= 3, category.name


def test_seed_can_run_again_without_duplicates(db_session):
    seed_basic(db_session)
    admin = db_session.scalar(select(User).where(User.role == Role.ADMIN))
    admin.password_hash = "zmienione w aplikacji"
    db_session.commit()

    result = seed_basic(db_session)

    assert result.created == {}
    assert count(db_session, User) == len(DEMO_USERS)
    db_session.refresh(admin)
    assert admin.password_hash == "zmienione w aplikacji"


def test_seed_does_not_undo_admin_changes(db_session):
    seed_basic(db_session)
    phones = db_session.scalar(select(Category).where(Category.name == "Telefony"))
    phones.name = "Smartfony"
    db_session.delete(
        db_session.scalar(select(Category).where(Category.name == "Parasole"))
    )
    point = db_session.scalar(select(PickupPoint).where(PickupPoint.building == "D1"))
    point.name = "Portiernia główna"
    student = db_session.scalar(
        select(User).where(User.email == "student3@znalezione.local")
    )
    db_session.delete(student)
    db_session.get(Setting, "max_active_claims").value = 5
    db_session.commit()

    result = seed_basic(db_session)

    assert result.created == {}
    names = set(db_session.scalars(select(Category.name)))
    assert "Smartfony" in names
    assert not names & {"Telefony", "Parasole"}
    assert count(db_session, PickupPoint) == len(PICKUP_POINTS)
    assert count(db_session, User) == len(DEMO_USERS) - 1
    assert db_session.get(Setting, "max_active_claims").value == 5


def test_seed_adds_missing_setting(db_session):
    seed_basic(db_session)
    db_session.delete(db_session.get(Setting, "photo_retention_days"))
    db_session.commit()

    assert seed_basic(db_session).created == {"ustawienia": 1}


def test_seed_cli_command(app, db_session):
    result = app.test_cli_runner().invoke(args=["seed"])

    assert result.exit_code == 0, result.output
    assert "konta demo: 6" in result.output
