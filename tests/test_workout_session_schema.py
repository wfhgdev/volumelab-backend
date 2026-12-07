from datetime import date, datetime
from decimal import Decimal
import pytest
from pydantic import ValidationError
from app.models.workout_session_model import SessionStatus
from app.schemas.workout_session_schema import (
    WorkoutSessionCreate,
    WorkoutSessionUpdate,
)


def test_create_accepts_valid_payload():
    payload = WorkoutSessionCreate(
        user_id=1,
        week_id=1,
        title="Sesion",
        session_date=date(2026, 11, 21),
        current_bodyweight_kg=Decimal("60.50"),
        observation="Prueba",
        public=False,
        status=SessionStatus.ABIERTO,
    )
    assert payload.user_id == 1
    assert payload.week_id == 1
    assert payload.current_bodyweight_kg == Decimal("60.50")
    assert payload.status == SessionStatus.ABIERTO


def test_create_requires_session_date():
    data = {"user_id": 1}
    with pytest.raises(ValidationError):
        WorkoutSessionCreate(**data)


def test_create_user_id_is_optional():
    data = {"session_date": date(2026, 11, 21)}
    session = WorkoutSessionCreate(**data)
    assert session.user_id is None


@pytest.mark.parametrize("user_id", [0, -1])
def test_create_rejects_invalid_user_id(user_id):
    with pytest.raises(ValidationError):
        WorkoutSessionCreate(user_id=user_id, session_date=date(2026, 11, 21))


@pytest.mark.parametrize("week_id", [0, -1])
def test_create_rejects_invalid_week_id(week_id):
    with pytest.raises(ValidationError):
        WorkoutSessionCreate(
            user_id=1,
            week_id=week_id,
            session_date=date(2026, 11, 21),
        )


@pytest.mark.parametrize("weight", [0, -0.01, "60,5", "75.555", Decimal("10000.00")])
def test_create_rejects_invalid_bodyweight(weight):
    with pytest.raises(ValidationError):
        WorkoutSessionCreate(
            user_id=1,
            session_date=date(2026, 11, 21),
            current_bodyweight_kg=weight,
        )


def test_create_rejects_long_title():
    with pytest.raises(ValidationError):
        WorkoutSessionCreate(user_id=1, session_date=date(2026, 11, 21), title="x" * 201)


def test_create_rejects_unknown_status():
    with pytest.raises(ValidationError):
        WorkoutSessionCreate(user_id=1, session_date=date(2026, 11, 21), status="abierto")


def test_create_rejects_closed_at_when_open():
    with pytest.raises(ValidationError):
        WorkoutSessionCreate(
            user_id=1,
            session_date=date(2026, 11, 21),
            closed_at=datetime(2026, 11, 21, 22, 0, 0),
            status=SessionStatus.ABIERTO,
        )


def test_create_requires_closed_at_when_closed():
    with pytest.raises(ValidationError):
        WorkoutSessionCreate(
            user_id=1,
            session_date=date(2026, 11, 21),
            status=SessionStatus.CERRADO,
        )


def test_create_accepts_closed_session():
    payload = WorkoutSessionCreate(
        user_id=1,
        session_date=date(2026, 11, 21),
        closed_at=datetime(2026, 11, 21, 22, 0, 0),
        status=SessionStatus.CERRADO,
    )
    assert payload.status == SessionStatus.CERRADO
    assert payload.closed_at == datetime(2026, 11, 21, 22, 0, 0)


def test_update_accepts_partial_payload():
    payload = WorkoutSessionUpdate(title="Nuevo titulo")
    assert payload.title == "Nuevo titulo"
    assert payload.user_id is None


@pytest.mark.parametrize("field", ["user_id", "session_date", "public", "status"])
def test_update_rejects_explicit_null_in_non_nullable_fields(field):
    with pytest.raises(ValidationError):
        WorkoutSessionUpdate(**{field: None})
