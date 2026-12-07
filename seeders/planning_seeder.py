from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models.app_user_model import AppUserModel, RoleUser, UserStatus
from app.models.mesocycle_model import MesocycleModel, MesocycleStatus
from app.models.training_week_model import TrainingWeekModel

# Plantillas de mesociclos relativas al lunes de la semana actual:
# (nombre, offset_semanas_inicio, num_semanas, estado)
MESOCYCLE_TEMPLATES: tuple[tuple[str, int, int, MesocycleStatus], ...] = (
    ("Mesociclo 1 - Hipertrofia Base", -5, 4, MesocycleStatus.FINALIZADO),
    ("Mesociclo 2 - Fuerza e Hipertrofia", -1, 4, MesocycleStatus.ACTIVO),
    ("Mesociclo 3 - Definición y Mantenimiento", 3, 3, MesocycleStatus.PLANIFICADO),
)


def _current_monday(reference: date) -> date:
    return reference - timedelta(days=reference.weekday())


def seed_planning(db: Session) -> dict[str, int]:
    """
    Puebla de forma idempotente las tablas `mesocycle` y `training_week`
    para todos los usuarios CLIENTE activos.
    """
    active_clients = (
        db.query(AppUserModel)
        .filter(
            AppUserModel.role == RoleUser.CLIENTE,
            AppUserModel.status == UserStatus.ACTIVO,
        )
        .order_by(AppUserModel.id.asc())
        .all()
    )
    if not active_clients:
        return {"mesocycles": 0, "training_weeks": 0}

    existing_mesocycles = {
        (m.user_id, m.name): m
        for m in db.query(MesocycleModel).all()
    }
    existing_weeks = {
        (w.mesocycle_id, w.week_order)
        for w in db.query(
            TrainingWeekModel.mesocycle_id,
            TrainingWeekModel.week_order,
        ).all()
    }

    monday = _current_monday(date.today())
    inserted_mesocycles = 0
    inserted_weeks = 0

    for user in active_clients:
        for name, start_week_offset, num_weeks, status in MESOCYCLE_TEMPLATES:
            meso_start = monday + timedelta(weeks=start_week_offset)
            meso_end = meso_start + timedelta(days=num_weeks * 7 - 1)

            meso_key = (user.id, name)
            mesocycle = existing_mesocycles.get(meso_key)
            if mesocycle is None:
                mesocycle = MesocycleModel(
                    user_id=user.id,
                    name=name,
                    start_date=meso_start,
                    end_date=meso_end,
                    status=status,
                )
                db.add(mesocycle)
                db.flush()
                existing_mesocycles[meso_key] = mesocycle
                inserted_mesocycles += 1

            for week_order in range(1, num_weeks + 1):
                week_key = (mesocycle.id, week_order)
                if week_key in existing_weeks:
                    continue
                week_start = mesocycle.start_date + timedelta(weeks=week_order - 1)
                if week_start > mesocycle.end_date:
                    continue
                week_end = min(week_start + timedelta(days=6), mesocycle.end_date)
                db.add(
                    TrainingWeekModel(
                        mesocycle_id=mesocycle.id,
                        week_order=week_order,
                        start_date=week_start,
                        end_date=week_end,
                    )
                )
                existing_weeks.add(week_key)
                inserted_weeks += 1

    if inserted_mesocycles or inserted_weeks:
        db.commit()

    return {
        "mesocycles": inserted_mesocycles,
        "training_weeks": inserted_weeks,
    }
