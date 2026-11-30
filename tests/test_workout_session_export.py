import csv
import io
from datetime import date
from decimal import Decimal

import pytest
from openpyxl import load_workbook

from app.models.app_user_model import AppUserModel, RoleUser
from app.models.audit_model import AuditAction, AuditModel
from app.models.mesocycle_model import MesocycleModel
from app.models.training_week_model import TrainingWeekModel
from app.models.workout_model import ExerciseType, WorkoutModel
from app.models.workout_session_model import SessionStatus, WorkoutSessionModel
from app.models.workout_set_model import WorkoutSetModel
from tests.conftest import create_auth_headers


@pytest.fixture(autouse=True)
def authenticate_client(client, test_user):
    client.headers.update(create_auth_headers(test_user))


@pytest.fixture
def export_session_with_sets(db_session, test_user):
    mesocycle = MesocycleModel(
        user_id=test_user.id,
        name="Mesociclo Hipertrofia",
        start_date=date(2026, 11, 1),
        end_date=date(2026, 11, 30),
    )
    db_session.add(mesocycle)
    db_session.flush()

    week = TrainingWeekModel(
        mesocycle_id=mesocycle.id,
        week_order=2,
        start_date=date(2026, 11, 8),
        end_date=date(2026, 11, 14),
    )
    db_session.add(week)
    db_session.flush()

    session = WorkoutSessionModel(
        user_id=test_user.id,
        week_id=week.id,
        title="Empuje A",
        session_date=date(2026, 11, 10),
        current_bodyweight_kg=Decimal("75.50"),
        observation="=cmd|'/C calc'!A0",
        public=False,
        status=SessionStatus.ABIERTO,
    )
    db_session.add(session)
    db_session.flush()

    bench = WorkoutModel(
        name="Press Banca Export",
        type=ExerciseType.DYNAMIC,
        is_bodyweight=False,
        allow_positive_ballast=True,
        allow_negative_ballast=False,
        public=True,
        created_by=test_user.id,
    )
    plank = WorkoutModel(
        name="Plancha Export",
        type=ExerciseType.ISOMETRIC,
        is_bodyweight=True,
        allow_positive_ballast=True,
        allow_negative_ballast=False,
        public=True,
        created_by=test_user.id,
    )
    db_session.add_all([bench, plank])
    db_session.flush()

    set_1 = WorkoutSetModel(
        session_id=session.id,
        exercise_id=bench.id,
        exercise_order=1,
        set_number=1,
        added_weight_kg=Decimal("80.00"),
        reps=8,
        rir=2,
        effective_weight_kg=Decimal("80.00"),
        one_rm_kg=Decimal("106.67"),
        one_rm_percentage=Decimal("75.00"),
        volume_load=Decimal("640.000"),
        completed=True,
        note="+buena serie",
    )
    set_2 = WorkoutSetModel(
        session_id=session.id,
        exercise_id=plank.id,
        exercise_order=2,
        set_number=1,
        added_weight_kg=Decimal("10.00"),
        duration_second=45,
        rir=1,
        effective_weight_kg=Decimal("85.50"),
        one_rm_kg=None,
        one_rm_percentage=None,
        volume_load=Decimal("3847.500"),
        completed=False,
        note="Isométrico",
    )
    db_session.add_all([set_1, set_2])
    db_session.commit()
    db_session.refresh(session)
    return session


def test_export_workout_session_csv(client, db_session, test_user, export_session_with_sets):
    response = client.get(f"/workout-sessions/{export_session_with_sets.id}/export?format=csv")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert (
        response.headers["content-disposition"]
        == f'attachment; filename="session_{export_session_with_sets.id}_2026-11-10.csv"'
    )

    text = response.content.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text)))
    assert len(rows) == 3
    assert rows[0][0] == "session_id"
    assert rows[1][6] == "Press Banca Export"
    assert rows[1][10] == "80.00"
    assert rows[1][18] == "'+buena serie"
    assert rows[2][6] == "Plancha Export"
    assert rows[2][12] == "45"

    audit_entry = (
        db_session.query(AuditModel)
        .filter(
            AuditModel.entity == "workout_session",
            AuditModel.record_id == str(export_session_with_sets.id),
            AuditModel.action == AuditAction.EXPORT,
        )
        .first()
    )
    assert audit_entry is not None
    assert audit_entry.user_id == test_user.id


def test_export_workout_session_xlsx(client, db_session, test_user, export_session_with_sets):
    response = client.get(f"/workout-sessions/{export_session_with_sets.id}/export?format=xlsx")

    assert response.status_code == 200
    assert (
        response.headers["content-type"]
        == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert (
        response.headers["content-disposition"]
        == f'attachment; filename="session_{export_session_with_sets.id}_2026-11-10.xlsx"'
    )

    workbook = load_workbook(io.BytesIO(response.content))
    assert workbook.sheetnames == ["Resumen", "Series"]

    summary_ws = workbook["Resumen"]
    summary_map = {summary_ws.cell(row=r, column=1).value: summary_ws.cell(row=r, column=2).value for r in range(2, summary_ws.max_row + 1)}
    assert summary_map["ID Sesión"] == export_session_with_sets.id
    assert summary_map["Título"] == "Empuje A"
    assert summary_map["Mesociclo"] == "Mesociclo Hipertrofia"
    assert summary_map["Semana"] == 2
    assert summary_map["Observación"] == "'=cmd|'/C calc'!A0"
    assert summary_map["Total series"] == 2
    assert summary_map["Series completadas"] == 1
    assert summary_map["Volumen total (kg)"] == pytest.approx(4487.5)

    sets_ws = workbook["Series"]
    assert sets_ws.max_row == 3
    assert sets_ws.cell(row=2, column=2).value == "Press Banca Export"
    assert sets_ws.cell(row=2, column=14).value == "'+buena serie"
    assert sets_ws.cell(row=3, column=2).value == "Plancha Export"
    assert sets_ws.cell(row=3, column=8).value == 45

    audit_entry = (
        db_session.query(AuditModel)
        .filter(
            AuditModel.entity == "workout_session",
            AuditModel.record_id == str(export_session_with_sets.id),
            AuditModel.action == AuditAction.EXPORT,
        )
        .first()
    )
    assert audit_entry is not None
    assert audit_entry.user_id == test_user.id


def test_export_empty_session_returns_headers_only(client, db_session, test_user):
    empty_session = WorkoutSessionModel(
        user_id=test_user.id,
        title="Sesión vacía",
        session_date=date(2026, 11, 15),
        public=False,
        status=SessionStatus.ABIERTO,
    )
    db_session.add(empty_session)
    db_session.commit()
    db_session.refresh(empty_session)

    csv_resp = client.get(f"/workout-sessions/{empty_session.id}/export?format=csv")
    assert csv_resp.status_code == 200
    csv_rows = list(csv.reader(io.StringIO(csv_resp.content.decode("utf-8-sig"))))
    assert len(csv_rows) == 1

    xlsx_resp = client.get(f"/workout-sessions/{empty_session.id}/export?format=xlsx")
    assert xlsx_resp.status_code == 200
    workbook = load_workbook(io.BytesIO(xlsx_resp.content))
    assert workbook.sheetnames == ["Resumen", "Series"]
    assert workbook["Series"].max_row == 1


def test_export_private_session_of_another_user_returns_404(client, db_session):
    other_user = AppUserModel(
        email="private_owner@volumelab.com",
        password_hash="hashed_secret_password",
        name="Private Owner",
        role=RoleUser.CLIENTE,
        status="ACTIVO",
    )
    db_session.add(other_user)
    db_session.flush()

    private_session = WorkoutSessionModel(
        user_id=other_user.id,
        session_date=date(2026, 11, 16),
        public=False,
    )
    db_session.add(private_session)
    db_session.commit()
    db_session.refresh(private_session)

    response = client.get(f"/workout-sessions/{private_session.id}/export?format=csv")
    assert response.status_code == 404

    audit_count = (
        db_session.query(AuditModel)
        .filter(
            AuditModel.entity == "workout_session",
            AuditModel.record_id == str(private_session.id),
            AuditModel.action == AuditAction.EXPORT,
        )
        .count()
    )
    assert audit_count == 0


def test_export_public_session_of_another_user_succeeds(client, db_session):
    other_user = AppUserModel(
        email="public_owner@volumelab.com",
        password_hash="hashed_secret_password",
        name="Public Owner",
        role=RoleUser.CLIENTE,
        status="ACTIVO",
    )
    db_session.add(other_user)
    db_session.flush()

    public_session = WorkoutSessionModel(
        user_id=other_user.id,
        title="Sesión pública",
        session_date=date(2026, 11, 17),
        public=True,
    )
    db_session.add(public_session)
    db_session.commit()
    db_session.refresh(public_session)

    response = client.get(f"/workout-sessions/{public_session.id}/export?format=csv")
    assert response.status_code == 200


def test_export_invalid_format_returns_422(client, export_session_with_sets):
    response = client.get(f"/workout-sessions/{export_session_with_sets.id}/export?format=pdf")
    assert response.status_code == 422
