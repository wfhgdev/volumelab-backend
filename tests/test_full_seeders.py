from datetime import date

from sqlalchemy import func

from app.models.app_user_model import AppUserModel, RoleUser, UserStatus
from app.models.audit_model import AuditAction, AuditModel
from app.models.mesocycle_model import MesocycleModel, MesocycleStatus
from app.models.muscle_group_model import MuscleGroupModel
from app.models.muscle_workout_model import MuscleWorkoutModel
from app.models.session_rate_model import SessionRateModel
from app.models.training_week_model import TrainingWeekModel
from app.models.weight_history_model import WeightHistoryModel
from app.models.workout_model import ExerciseType, WorkoutModel
from app.models.workout_rate_model import WorkoutRateModel
from app.models.workout_session_model import SessionStatus, WorkoutSessionModel
from app.models.workout_set_model import WorkoutSetModel
from seeders import run as seeder_run
from seeders.admin_seeder import seed_admin
from seeders.audit_seeder import seed_audits
from seeders.catalog_seeder import seed_catalog
from seeders.planning_seeder import seed_planning
from seeders.session_rate_seeder import seed_session_rates
from seeders.training_seeder import seed_training
from seeders.user_seeder import DEMO_USERS, seed_users
from seeders.weight_history_seeder import seed_weight_history
from seeders.workout_rate_seeder import DEFAULT_WORKOUT_RATES_PER_USER, seed_workout_rates


def test_full_seeder_pipeline_populates_all_tables_and_is_idempotent(db_session):
    admin = seed_admin(db_session)
    assert admin is not None

    users_created = seed_users(db_session)
    assert users_created == len(DEMO_USERS)

    catalog_stats = seed_catalog(db_session)
    assert catalog_stats["muscle_groups"] > 0
    assert catalog_stats["workouts"] > 0
    assert catalog_stats["muscle_workouts"] > 0

    weights_created = seed_weight_history(db_session)
    assert weights_created > 0

    planning_stats = seed_planning(db_session)
    assert planning_stats["mesocycles"] > 0
    assert planning_stats["training_weeks"] > 0

    training_stats = seed_training(db_session)
    assert training_stats["workout_sessions"] > 0
    assert training_stats["workout_sets"] > 0

    session_rates_created = seed_session_rates(db_session)
    assert session_rates_created > 0

    workout_rates_created = seed_workout_rates(db_session)
    total_users = db_session.query(func.count(AppUserModel.id)).scalar()
    assert workout_rates_created == total_users * DEFAULT_WORKOUT_RATES_PER_USER

    audits_created = seed_audits(db_session)
    assert audits_created > 0

    # Comprobar que las 12 tablas del esquema tienen registros
    all_models = [
        AppUserModel,
        WeightHistoryModel,
        MuscleGroupModel,
        WorkoutModel,
        MuscleWorkoutModel,
        MesocycleModel,
        TrainingWeekModel,
        WorkoutSessionModel,
        WorkoutSetModel,
        SessionRateModel,
        WorkoutRateModel,
        AuditModel,
    ]
    for model in all_models:
        assert db_session.query(model).count() > 0, f"Tabla vacía: {model.__tablename__}"

    # Comprobar variedad de estados y reglas de dominio
    roles = {r for (r,) in db_session.query(AppUserModel.role).distinct().all()}
    assert roles == {RoleUser.ADMIN, RoleUser.CLIENTE}
    statuses = {s for (s,) in db_session.query(AppUserModel.status).distinct().all()}
    assert statuses == {UserStatus.ACTIVO, UserStatus.BLOQUEADO}

    meso_statuses = {s for (s,) in db_session.query(MesocycleModel.status).distinct().all()}
    assert meso_statuses == {
        MesocycleStatus.FINALIZADO,
        MesocycleStatus.ACTIVO,
        MesocycleStatus.PLANIFICADO,
    }

    session_statuses = {s for (s,) in db_session.query(WorkoutSessionModel.status).distinct().all()}
    assert session_statuses == {SessionStatus.ABIERTO, SessionStatus.CERRADO}
    assert db_session.query(WorkoutSessionModel).filter(WorkoutSessionModel.week_id.is_(None)).count() > 0
    assert db_session.query(WorkoutSessionModel).filter(WorkoutSessionModel.public.is_(True)).count() > 0
    assert db_session.query(WorkoutSessionModel).filter(WorkoutSessionModel.session_date > date.today()).count() > 0

    # Comprobar series dinámicas e isométricas y coherencia de métricas
    dynamic_sets = (
        db_session.query(WorkoutSetModel)
        .join(WorkoutModel, WorkoutSetModel.exercise_id == WorkoutModel.id)
        .filter(WorkoutModel.type == ExerciseType.DYNAMIC)
        .all()
    )
    isometric_sets = (
        db_session.query(WorkoutSetModel)
        .join(WorkoutModel, WorkoutSetModel.exercise_id == WorkoutModel.id)
        .filter(WorkoutModel.type == ExerciseType.ISOMETRIC)
        .all()
    )
    assert len(dynamic_sets) > 0
    assert len(isometric_sets) > 0
    assert all(s.reps is not None and s.duration_second is None and s.one_rm_kg is not None for s in dynamic_sets)
    assert all(s.duration_second is not None and s.reps is None and s.one_rm_kg is None for s in isometric_sets)

    # Comprobar que cada usuario tiene exactamente 10 ejercicios votados
    rates_per_user = (
        db_session.query(WorkoutRateModel.user_id, func.count(WorkoutRateModel.id))
        .group_by(WorkoutRateModel.user_id)
        .all()
    )
    assert len(rates_per_user) == total_users
    assert all(count == DEFAULT_WORKOUT_RATES_PER_USER for _, count in rates_per_user)

    # Comprobar que audit cubre las 4 acciones del enum
    audit_actions = {a for (a,) in db_session.query(AuditModel.action).distinct().all()}
    assert audit_actions == {
        AuditAction.INSERT,
        AuditAction.UPDATE,
        AuditAction.DELETE,
        AuditAction.EXPORT,
    }

    # Segunda ejecución: idempotencia total (0 nuevos registros en toda la cadena)
    assert seed_admin(db_session) is None
    assert seed_users(db_session) == 0
    assert seed_catalog(db_session) == {
        "muscle_groups": 0,
        "workouts": 0,
        "updated_workout_images": 0,
        "muscle_workouts": 0,
    }
    assert seed_weight_history(db_session) == 0
    assert seed_planning(db_session) == {"mesocycles": 0, "training_weeks": 0}
    assert seed_training(db_session) == {"workout_sessions": 0, "workout_sets": 0}
    assert seed_session_rates(db_session) == 0
    assert seed_workout_rates(db_session) == 0
    assert seed_audits(db_session) == 0


def test_seeder_run_all_executes_in_dependency_order(monkeypatch):
    calls: list[str] = []

    class DummySession:
        def close(self):
            calls.append("close")

    monkeypatch.setattr(seeder_run, "SessionLocal", lambda: DummySession())
    monkeypatch.setattr(seeder_run, "seed_admin", lambda db: calls.append("admin") or None)
    monkeypatch.setattr(seeder_run, "seed_users", lambda db: calls.append("users") or 0)
    monkeypatch.setattr(
        seeder_run,
        "seed_catalog",
        lambda db: calls.append("catalog") or {
            "muscle_groups": 0,
            "workouts": 0,
            "updated_workout_images": 0,
            "muscle_workouts": 0,
        },
    )
    monkeypatch.setattr(seeder_run, "seed_weight_history", lambda db: calls.append("weight_history") or 0)
    monkeypatch.setattr(
        seeder_run,
        "seed_planning",
        lambda db: calls.append("planning") or {"mesocycles": 0, "training_weeks": 0},
    )
    monkeypatch.setattr(
        seeder_run,
        "seed_training",
        lambda db: calls.append("training") or {"workout_sessions": 0, "workout_sets": 0},
    )
    monkeypatch.setattr(
        seeder_run,
        "seed_session_rates",
        lambda db, per_user=10: calls.append(f"session_rate:{per_user}") or 0,
    )
    monkeypatch.setattr(
        seeder_run,
        "seed_workout_rates",
        lambda db, per_user=10: calls.append(f"workout_rate:{per_user}") or 0,
    )
    monkeypatch.setattr(seeder_run, "seed_audits", lambda db: calls.append("audit") or 0)
    monkeypatch.setattr("sys.argv", ["seeders.run", "--entity", "all"])

    seeder_run.main()

    assert calls == [
        "admin",
        "users",
        "catalog",
        "weight_history",
        "planning",
        "training",
        "session_rate:10",
        "workout_rate:10",
        "audit",
        "close",
    ]
