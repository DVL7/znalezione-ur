from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from app.db import Base
from app.models import (
    Category,
    Claim,
    ClaimStatus,
    FoundItem,
    Handover,
    HandoverType,
    ItemSecret,
    LostReport,
    PickupPoint,
    Role,
    User,
)

SPEC_TABLES = {
    "users",
    "token_blocklist",
    "password_reset_tokens",
    "pickup_points",
    "categories",
    "found_items",
    "item_secrets",
    "item_photos",
    "control_questions",
    "lost_reports",
    "match_suggestions",
    "claims",
    "claim_answers",
    "handovers",
    "audit_log",
    "settings",
}


@pytest.fixture
def staff(db_session):
    point = PickupPoint(name="Punkt testowy", building="A0")
    user = User(
        email="staff@test.local",
        password_hash="x",
        first_name="Jan",
        last_name="Test",
        role=Role.STAFF,
        pickup_point=point,
    )
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture
def student(db_session):
    user = User(
        email="student@test.local", password_hash="x", first_name="A", last_name="B"
    )
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture
def make_item(db_session, staff):
    category = Category(name="Portfele testowe")
    db_session.add(category)
    db_session.flush()

    def make(title="Czarny portfel", description="", **secret):
        found_at = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)
        item = FoundItem(
            inventory_no=f"ZN/TEST/{db_session.scalar(select(func.count(FoundItem.id)))}",
            category_id=category.id,
            pickup_point_id=staff.pickup_point_id,
            public_title=title,
            public_description=description,
            found_at=found_at,
            found_building="A0",
            registered_by=staff.id,
            transfer_deadline=found_at.date() + timedelta(days=30),
            secret=ItemSecret(**secret),
        )
        db_session.add(item)
        db_session.flush()
        return item

    return make


def flush_fails(db_session, *objects):
    db_session.add_all(objects)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_all_spec_tables_have_models():
    # SPEC, sekcja 5, bez notifications (aplikacja nie wysyła powiadomień).
    assert set(Base.metadata.tables) == SPEC_TABLES


def test_new_user_gets_defaults(db_session, student):
    db_session.refresh(student)

    assert student.role is Role.USER
    assert student.is_active is True
    assert student.totp_enabled is False
    assert student.created_at is not None


def test_email_must_be_lowercase(db_session):
    flush_fails(
        db_session,
        User(email="Ola@Test.local", password_hash="x", first_name="O", last_name="Z"),
    )


def test_unknown_status_is_rejected_by_database(db_session, make_item):
    item = make_item()

    with pytest.raises(IntegrityError):
        db_session.execute(
            text("UPDATE found_items SET status = 'lost' WHERE id = :id"),
            {"id": item.id},
        )
    db_session.rollback()


def test_claim_attempts_are_limited_to_two(db_session, make_item, student):
    item = make_item()
    for attempt in (1, 2):
        db_session.add(Claim(item_id=item.id, user_id=student.id, attempt_no=attempt))
    db_session.flush()

    flush_fails(db_session, Claim(item_id=item.id, user_id=student.id, attempt_no=3))


def test_claim_attempt_number_cannot_repeat(db_session, make_item, student):
    item = make_item()
    db_session.add(Claim(item_id=item.id, user_id=student.id, attempt_no=1))
    db_session.flush()

    flush_fails(db_session, Claim(item_id=item.id, user_id=student.id, attempt_no=1))


def test_owner_handover_needs_claim(db_session, make_item, student, staff):
    item = make_item()
    claim = Claim(
        item_id=item.id,
        user_id=student.id,
        attempt_no=1,
        status=ClaimStatus.ACCEPTED,
    )
    db_session.add(claim)
    db_session.flush()

    flush_fails(
        db_session,
        Handover(
            item_id=item.id,
            type=HandoverType.OWNER,
            handled_by=staff.id,
            id_document_checked=True,
        ),
    )


def test_handover_claim_must_be_for_the_same_item(
    db_session, make_item, student, staff
):
    claimed, other = make_item(), make_item("Inny portfel")
    claim = Claim(
        item_id=claimed.id,
        user_id=student.id,
        attempt_no=1,
        status=ClaimStatus.ACCEPTED,
    )
    db_session.add(claim)
    db_session.flush()

    def handover(item):
        return Handover(
            item_id=item.id,
            type=HandoverType.OWNER,
            claim_id=claim.id,
            handled_by=staff.id,
            id_document_checked=True,
        )

    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.add(handover(other))
    db_session.add(handover(claimed))
    db_session.flush()


def test_item_has_at_most_one_accepted_claim(db_session, make_item, student, staff):
    item = make_item()

    def claim(user, status):
        return Claim(item_id=item.id, user_id=user.id, attempt_no=1, status=status)

    db_session.add(claim(student, ClaimStatus.ACCEPTED))
    db_session.flush()

    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.add(claim(staff, ClaimStatus.ACCEPTED))
    db_session.add(claim(staff, ClaimStatus.SUBMITTED))
    db_session.flush()


def test_item_can_be_handed_over_only_once(db_session, make_item, staff):
    item = make_item()
    db_session.add(
        Handover(item_id=item.id, type=HandoverType.STAROSTA, handled_by=staff.id)
    )
    db_session.flush()

    flush_fails(
        db_session,
        Handover(item_id=item.id, type=HandoverType.STAROSTA, handled_by=staff.id),
    )


def test_lost_report_date_range_is_checked(db_session, student):
    flush_fails(
        db_session,
        LostReport(
            user_id=student.id,
            title="Klucze",
            description="Pęk kluczy",
            lost_from=date(2026, 12, 10),
            lost_to=date(2026, 12, 1),
        ),
    )


def _search(db_session, phrase):
    query = func.plainto_tsquery("polish", phrase)
    return db_session.scalars(
        select(FoundItem.public_title).where(FoundItem.search_tsv.op("@@")(query))
    ).all()


def test_search_uses_polish_stemming(db_session, make_item):
    make_item("Portfel z kartą miejską", "Znaleziony w czytelni")

    assert _search(db_session, "portfela") == ["Portfel z kartą miejską"]
    assert _search(db_session, "czytelnia") == ["Portfel z kartą miejską"]


def test_search_does_not_reveal_secret_features(db_session, make_item):
    make_item("Czarny portfel", brand="Wittchen", distinctive_marks="naklejka z kotem")

    assert _search(db_session, "Wittchen") == []
    assert _search(db_session, "kot") == []
