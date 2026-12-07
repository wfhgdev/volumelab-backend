from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.app_user_model import AppUserModel, RoleUser, UserStatus
from app.models.audit_model import AuditAction, AuditModel
from app.models.mesocycle_model import MesocycleModel
from app.models.muscle_group_model import MuscleGroupModel
from app.models.muscle_workout_model import MuscleWorkoutModel
from app.models.session_rate_model import SessionRateModel
from app.models.training_week_model import TrainingWeekModel
from app.models.weight_history_model import WeightHistoryModel
from app.models.workout_model import WorkoutModel
from app.models.workout_rate_model import WorkoutRateModel
from app.models.workout_session_model import WorkoutSessionModel
from app.models.workout_set_model import WorkoutSetModel


def seed_audits(db: Session) -> int:
    """
    Puebla de forma idempotente trazas de auditoría de ejemplo en la tabla `audit`
    cubriendo todas las acciones (INSERT, UPDATE, DELETE, EXPORT) sobre registros reales.
    """
    admin = (
        db.query(AppUserModel)
        .filter(AppUserModel.role == RoleUser.ADMIN)
        .order_by(AppUserModel.id.asc())
        .first()
    )
    active_clients = (
        db.query(AppUserModel)
        .filter(
            AppUserModel.role == RoleUser.CLIENTE,
            AppUserModel.status == UserStatus.ACTIVO,
        )
        .order_by(AppUserModel.id.asc())
        .all()
    )
    if admin is None and not active_clients:
        return 0

    existing_keys = {
        (row.user_id, row.entity, row.record_id, row.action, row.endpoint)
        for row in db.query(
            AuditModel.user_id,
            AuditModel.entity,
            AuditModel.record_id,
            AuditModel.action,
            AuditModel.endpoint,
        ).all()
    }

    events: list[tuple[int | None, str, str, AuditAction, str]] = []

    # Eventos administrativos de catálogo
    if admin is not None:
        mg = db.query(MuscleGroupModel).order_by(MuscleGroupModel.id.asc()).first()
        if mg is not None:
            events.append((admin.id, "muscle_group", str(mg.id), AuditAction.INSERT, "POST /muscle-groups/"))

        workout = db.query(WorkoutModel).order_by(WorkoutModel.id.asc()).first()
        if workout is not None:
            events.append((admin.id, "workout", str(workout.id), AuditAction.INSERT, "POST /workouts/"))
            events.append((admin.id, "workout", str(workout.id), AuditAction.UPDATE, f"PUT /workouts/{workout.id}"))

        mw = db.query(MuscleWorkoutModel).order_by(MuscleWorkoutModel.workout_id.asc()).first()
        if mw is not None:
            events.append(
                (
                    admin.id,
                    "muscle_workout",
                    f"{mw.workout_id}:{mw.muscle_group_id}",
                    AuditAction.INSERT,
                    "POST /muscle-workouts/",
                )
            )

    # Eventos de actividad de clientes (registro, peso, planificación, sesiones, series, ratings, export)
    for client in active_clients[:5]:
        events.append((client.id, "app_user", str(client.id), AuditAction.INSERT, "POST /auth/register"))

        wh = (
            db.query(WeightHistoryModel)
            .filter(WeightHistoryModel.user_id == client.id)
            .order_by(WeightHistoryModel.created_at.desc())
            .first()
        )
        if wh is not None:
            events.append((client.id, "weight_history", str(wh.id), AuditAction.INSERT, "POST /weight-history/"))

        meso = (
            db.query(MesocycleModel)
            .filter(MesocycleModel.user_id == client.id)
            .order_by(MesocycleModel.id.asc())
            .first()
        )
        if meso is not None:
            events.append((client.id, "mesocycle", str(meso.id), AuditAction.INSERT, "POST /mesocycles/"))
            events.append((client.id, "mesocycle", str(meso.id), AuditAction.UPDATE, f"PUT /mesocycles/{meso.id}"))

            week = (
                db.query(TrainingWeekModel)
                .filter(TrainingWeekModel.mesocycle_id == meso.id)
                .order_by(TrainingWeekModel.week_order.asc())
                .first()
            )
            if week is not None:
                events.append((client.id, "training_week", str(week.id), AuditAction.INSERT, "POST /training-weeks/"))

        session = (
            db.query(WorkoutSessionModel)
            .filter(WorkoutSessionModel.user_id == client.id)
            .order_by(WorkoutSessionModel.session_date.desc())
            .first()
        )
        if session is not None:
            events.append((client.id, "workout_session", str(session.id), AuditAction.INSERT, "POST /workout-sessions/"))
            events.append(
                (client.id, "workout_session", str(session.id), AuditAction.UPDATE, f"PUT /workout-sessions/{session.id}")
            )
            events.append(
                (
                    client.id,
                    "workout_session",
                    str(session.id),
                    AuditAction.EXPORT,
                    f"GET /workout-sessions/{session.id}/export",
                )
            )

            wset = (
                db.query(WorkoutSetModel)
                .filter(WorkoutSetModel.session_id == session.id)
                .order_by(WorkoutSetModel.id.asc())
                .first()
            )
            if wset is not None:
                events.append((client.id, "workout_set", str(wset.id), AuditAction.INSERT, "POST /workout-sets/"))
                events.append((client.id, "workout_set", str(wset.id), AuditAction.DELETE, f"DELETE /workout-sets/{wset.id}"))

        srate = (
            db.query(SessionRateModel)
            .filter(SessionRateModel.user_id == client.id)
            .order_by(SessionRateModel.id.asc())
            .first()
        )
        if srate is not None:
            events.append((client.id, "session_rate", str(srate.id), AuditAction.INSERT, "POST /session-rates/upsert"))

        wrate = (
            db.query(WorkoutRateModel)
            .filter(WorkoutRateModel.user_id == client.id)
            .order_by(WorkoutRateModel.id.asc())
            .first()
        )
        if wrate is not None:
            events.append((client.id, "workout_rate", str(wrate.id), AuditAction.INSERT, "POST /workout-rates/upsert"))

    base_time = datetime.now().replace(microsecond=0) - timedelta(hours=len(events))
    inserted = 0
    for idx, (user_id, entity, record_id, action, endpoint) in enumerate(events):
        key = (user_id, entity, record_id, action, endpoint)
        if key in existing_keys:
            continue

        db.add(
            AuditModel(
                user_id=user_id,
                entity=entity,
                record_id=record_id,
                action=action,
                endpoint=endpoint,
                created_at=base_time + timedelta(hours=idx),
            )
        )
        existing_keys.add(key)
        inserted += 1

    if inserted > 0:
        db.commit()
    return inserted
