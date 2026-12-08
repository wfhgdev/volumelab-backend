import csv
import io
from datetime import date
from decimal import Decimal

import pytest
from openpyxl import load_workbook
from pytest_bdd import given, scenarios, then, when

from app.models.app_user_model import AppUserModel, RoleUser
from app.models.audit_model import AuditAction, AuditModel
from app.models.mesocycle_model import MesocycleModel
from app.models.training_week_model import TrainingWeekModel
from app.models.workout_model import ExerciseType, WorkoutModel
from app.models.workout_session_model import SessionStatus, WorkoutSessionModel
from app.models.workout_set_model import WorkoutSetModel
from tests.conftest import create_auth_headers


scenarios("../features/session_export.feature")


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
    assert rows[0][-1] == "volume_unit"
    assert rows[1][-1] == "kg·rep"
    assert rows[2][-1] == "kg·s"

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
    assert "Volumen total (kg)" not in summary_map
    assert summary_map["Dynamic volume (kg·rep)"] == pytest.approx(640)
    assert summary_map["Isometric volume (kg·s)"] == pytest.approx(3847.5)

    sets_ws = workbook["Series"]
    assert sets_ws.max_row == 3
    assert sets_ws.cell(row=2, column=2).value == "Press Banca Export"
    assert sets_ws.cell(row=2, column=14).value == "'+buena serie"
    assert sets_ws.cell(row=3, column=2).value == "Plancha Export"
    assert sets_ws.cell(row=3, column=8).value == 45
    assert sets_ws.cell(row=1, column=12).value == "Volume"
    assert sets_ws.cell(row=1, column=15).value == "Volume unit"
    assert sets_ws.cell(row=2, column=15).value == "kg·rep"
    assert sets_ws.cell(row=3, column=15).value == "kg·s"
    assert sets_ws.auto_filter.ref == "A1:O3"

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
    summary = read_export_summary(workbook)
    assert summary["Dynamic volume (kg·rep)"] == 0
    assert summary["Isometric volume (kg·s)"] == 0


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


def read_export_summary(workbook):
    return dict(workbook["Resumen"].iter_rows(min_row=2, values_only=True))


@pytest.mark.parametrize("export_format", ["csv", "xlsx"])
@pytest.mark.parametrize("viewer", ["owner", "other_client", "admin"])
def test_export_respects_related_resource_privacy(
    client, db_session, test_user, user_factory, export_session_with_sets, export_format, viewer
):
    session = export_session_with_sets
    session.public = True
    exercise = db_session.query(WorkoutModel).filter_by(name="Press Banca Export").one()
    exercise.public = False
    db_session.commit()
    users = {
        "owner": test_user,
        "other_client": user_factory(),
        "admin": user_factory(role="ADMIN"),
    }
    actor = users[viewer]
    client.headers.update(create_auth_headers(actor))

    if viewer == "other_client":
        assert client.get(f"/mesocycles/{session.week.mesocycle_id}").status_code == 404
        assert client.get(f"/training-weeks/{session.week_id}").status_code == 404
        assert client.get(f"/workouts/{exercise.id}").status_code == 404

    response = client.get(f"/workout-sessions/{session.id}/export?format={export_format}")
    assert response.status_code == 200
    can_read_private = viewer != "other_client"

    if export_format == "csv":
        rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
        assert len(rows) == 2
        assert rows[0]["exercise_name"] == (exercise.name if can_read_private else "")
        assert rows[1]["exercise_name"] == "Plancha Export"
        assert rows[0]["volume_load"] == "640.000"
    else:
        workbook = load_workbook(io.BytesIO(response.content))
        summary = read_export_summary(workbook)
        assert summary["Mesociclo"] == ("Mesociclo Hipertrofia" if can_read_private else None)
        assert summary["Semana"] == (2 if can_read_private else None)
        assert summary["Usuario"] == (test_user.name if can_read_private else str(test_user.id))
        assert workbook["Series"].cell(2, 2).value == (exercise.name if can_read_private else None)
        assert workbook["Series"].max_row == 3
        assert summary["Dynamic volume (kg·rep)"] == 640

    audit_entry = db_session.query(AuditModel).filter_by(
        entity="workout_session", record_id=str(session.id), action=AuditAction.EXPORT
    ).one()
    assert audit_entry.user_id == actor.id


def test_session_owner_cannot_export_another_users_private_exercise_name(
    client, db_session, user_factory, export_session_with_sets
):
    exercise = db_session.query(WorkoutModel).filter_by(name="Press Banca Export").one()
    exercise.created_by = user_factory().id
    exercise.public = False
    db_session.commit()

    response = client.get(f"/workout-sessions/{export_session_with_sets.id}/export?format=csv")
    assert response.status_code == 200
    rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
    assert rows[0]["exercise_name"] == ""
    assert rows[0]["volume_load"] == "640.000"


def test_xlsx_export_handles_control_characters_accepted_by_api(
    client, db_session, export_session_with_sets
):
    session_id = export_session_with_sets.id
    response = client.put(
        f"/workout-sessions/{session_id}",
        json={"title": "\u0001=1+1", "observation": "Before\u000bAfter\nNext"},
    )
    assert response.status_code == 200
    workout_set = db_session.query(WorkoutSetModel).filter_by(
        session_id=session_id, exercise_order=1
    ).one()
    workout_set.note = "Before\u000eAfter"
    db_session.commit()

    response = client.get(f"/workout-sessions/{session_id}/export?format=xlsx")
    assert response.status_code == 200
    workbook = load_workbook(io.BytesIO(response.content))
    summary = read_export_summary(workbook)
    assert summary["Título"] == "'=1+1"
    assert summary["Observación"] == "BeforeAfter\nNext"
    assert workbook["Series"].cell(2, 14).value == "BeforeAfter"
    assert workbook["Resumen"].cell(4, 2).data_type == "s"
    db_session.refresh(export_session_with_sets)
    assert export_session_with_sets.observation == "Before\u000bAfter\nNext"


@pytest.mark.parametrize("exercise_type", [ExerciseType.DYNAMIC, ExerciseType.ISOMETRIC])
def test_xlsx_totals_handle_single_type_and_null_volume(
    client, db_session, export_session_with_sets, exercise_type
):
    session_id = export_session_with_sets.id
    for workout_set, exercise in db_session.query(WorkoutSetModel, WorkoutModel).join(
        WorkoutModel, WorkoutSetModel.exercise_id == WorkoutModel.id
    ).filter(WorkoutSetModel.session_id == session_id):
        if exercise.type != exercise_type:
            db_session.delete(workout_set)
        else:
            workout_set.volume_load = None
    db_session.commit()

    response = client.get(f"/workout-sessions/{session_id}/export?format=xlsx")
    assert response.status_code == 200
    summary = read_export_summary(load_workbook(io.BytesIO(response.content)))
    assert summary["Dynamic volume (kg·rep)"] == 0
    assert summary["Isometric volume (kg·s)"] == 0


@given("a public session linked to private planning and a private exercise", target_fixture="exported_session")
def public_session_with_private_resources(db_session, export_session_with_sets):
    export_session_with_sets.public = True
    exercise = db_session.query(WorkoutModel).filter_by(name="Press Banca Export").one()
    exercise.public = False
    db_session.commit()
    return export_session_with_sets


@given("another authenticated client")
def authenticate_export_viewer(client, user_factory):
    client.headers.update(create_auth_headers(user_factory()))


@given("a session with XML control characters", target_fixture="exported_session")
def session_with_xml_controls(client, export_session_with_sets):
    response = client.put(
        f"/workout-sessions/{export_session_with_sets.id}",
        json={"observation": "Before\u0001After"},
    )
    assert response.status_code == 200
    return export_session_with_sets


@given("a session with dynamic and isometric sets", target_fixture="exported_session")
def mixed_exercise_session(export_session_with_sets):
    return export_session_with_sets


@when("I export the session to Excel", target_fixture="export_workbook")
def export_session_to_excel(client, exported_session):
    response = client.get(f"/workout-sessions/{exported_session.id}/export?format=xlsx")
    assert response.status_code == 200
    return load_workbook(io.BytesIO(response.content))


@then("private planning and exercise names are hidden while set metrics are preserved")
def assert_related_resources_are_hidden(export_workbook):
    summary = read_export_summary(export_workbook)
    assert summary["Mesociclo"] is None
    assert summary["Semana"] is None
    assert export_workbook["Series"].cell(2, 2).value is None
    assert export_workbook["Series"].cell(2, 12).value == 640
    assert export_workbook["Series"].max_row == 3


@then("the observation is exported without invalid XML characters")
def assert_xml_controls_are_removed(export_workbook):
    assert read_export_summary(export_workbook)["Observación"] == "BeforeAfter"


@then("dynamic and isometric volumes have separate totals and units")
def assert_volumes_are_separated(export_workbook):
    summary = read_export_summary(export_workbook)
    assert summary["Dynamic volume (kg·rep)"] == 640
    assert summary["Isometric volume (kg·s)"] == 3847.5
    assert "Volumen total (kg)" not in summary
    assert export_workbook["Series"].cell(2, 15).value == "kg·rep"
    assert export_workbook["Series"].cell(3, 15).value == "kg·s"
