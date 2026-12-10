from datetime import date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.app_user_model import AppUserModel, RoleUser, UserStatus
from app.models.mesocycle_model import MesocycleModel, MesocycleStatus
from app.models.training_week_model import TrainingWeekModel
from app.models.weight_history_model import WeightHistoryModel
from app.models.workout_model import ExerciseType, WorkoutModel
from app.models.workout_session_model import SessionStatus, WorkoutSessionModel
from app.models.workout_set_model import WorkoutSetModel

MAX_PUBLIC_SESSIONS_PER_CLIENT = 20


def _quantize(value: Decimal, quantum: str) -> Decimal:
    return value.quantize(Decimal(quantum))


def _resolve_bodyweight_snapshot(
    weight_entries: list[WeightHistoryModel],
    session_date: date,
) -> Decimal:
    """Devuelve el último peso registrado hasta `session_date` (RN-01)."""
    if not weight_entries:
        return Decimal("75.00")

    cutoff = datetime.combine(session_date, time(23, 59, 59))
    eligible = [entry for entry in weight_entries if entry.created_at <= cutoff]
    if eligible:
        return Decimal(str(eligible[-1].weight_kg)).quantize(Decimal("0.01"))
    return Decimal(str(weight_entries[0].weight_kg)).quantize(Decimal("0.01"))


def _build_set_metrics(
    workout: WorkoutModel,
    bodyweight: Decimal,
    progression_step: int,
    set_number: int,
) -> dict:
    """
    Calcula métricas coherentes con RN-02, RN-03, RN-04, RN-09, RN-10, RN-12 y
    `app.controllers.workout_set_controller._calculate_values`.
    """
    if workout.is_bodyweight:
        if workout.allow_negative_ballast and set_number == 3 and bodyweight > Decimal("20.00"):
            added_weight: Decimal | None = Decimal("-10.00")
        elif workout.allow_positive_ballast and progression_step > 0:
            added_weight = _quantize(Decimal("2.50") * Decimal(min(progression_step, 6)), "0.01")
        else:
            added_weight = Decimal("0.00")
        effective = _quantize(bodyweight + added_weight, "0.01")
        if effective <= 0:
            added_weight = Decimal("0.00")
            effective = bodyweight
    else:
        base_load = Decimal("30.00") + Decimal((workout.id % 7) * 5)
        increment = Decimal("2.50") * Decimal(progression_step)
        drop = Decimal("2.50") * Decimal(set_number - 1) if set_number > 2 else Decimal("0.00")
        added_weight = _quantize(max(Decimal("5.00"), base_load + increment - drop), "0.01")
        effective = added_weight

    if workout.type == ExerciseType.ISOMETRIC:
        duration_second = 30 + (progression_step * 5) - ((set_number - 1) * 5)
        duration_second = max(15, duration_second)
        rir = max(0, min(3, 3 - (set_number - 1)))
        volume_load = _quantize(effective * Decimal(duration_second), "0.001")
        return {
            "added_weight_kg": added_weight,
            "reps": None,
            "duration_second": duration_second,
            "rir": rir,
            "effective_weight_kg": effective,
            "one_rm_kg": None,
            "one_rm_percentage": None,
            "volume_load": volume_load,
        }

    reps = max(6, 10 + (progression_step % 3) - (set_number - 1))
    rir = max(0, min(3, 3 - (set_number - 1)))
    raw_one_rm = effective * (Decimal("1") + (Decimal(reps + rir) / Decimal("30")))
    volume_load = _quantize(effective * Decimal(reps), "0.001")
    one_rm_kg = _quantize(raw_one_rm, "0.01")
    one_rm_percentage = _quantize((effective / raw_one_rm) * Decimal("100"), "0.01")
    return {
        "added_weight_kg": added_weight,
        "reps": reps,
        "duration_second": None,
        "rir": rir,
        "effective_weight_kg": effective,
        "one_rm_kg": one_rm_kg,
        "one_rm_percentage": one_rm_percentage,
        "volume_load": volume_load,
    }


def _select_session_exercises(
    external_dynamic: list[WorkoutModel],
    bodyweight_dynamic: list[WorkoutModel],
    isometrics: list[WorkoutModel],
    fallback_all: list[WorkoutModel],
    user_idx: int,
    variant: int,
) -> list[WorkoutModel]:
    """Selecciona entre 3 y 4 ejercicios distintos combinando dinámicos, corporales e isométricos."""
    chosen: list[WorkoutModel] = []
    seen_ids: set[int] = set()

    def _pick_from(pool: list[WorkoutModel], count: int, offset: int) -> None:
        if not pool:
            return
        n = len(pool)
        for i in range(n):
            if count <= 0:
                break
            candidate = pool[(offset + i) % n]
            if candidate.id not in seen_ids:
                chosen.append(candidate)
                seen_ids.add(candidate.id)
                count -= 1

    base_offset = user_idx * 7 + variant * 3
    if variant == 2:
        # Sesión libre de core/calistenia: priorizar corporales + isométricos
        _pick_from(bodyweight_dynamic, 2, base_offset)
        _pick_from(isometrics, 1, base_offset)
        _pick_from(external_dynamic, 1, base_offset)
    else:
        _pick_from(external_dynamic, 2, base_offset)
        _pick_from(bodyweight_dynamic, 1, base_offset)
        _pick_from(isometrics, 1, base_offset)

    if len(chosen) < min(3, len(fallback_all)):
        _pick_from(fallback_all, min(3, len(fallback_all)) - len(chosen), base_offset)

    return chosen


def seed_training(db: Session) -> dict[str, int]:
    """
    Puebla de forma idempotente las tablas `workout_session` y `workout_set`
    para los usuarios CLIENTE activos.

    Respeta RN-07 insertando siempre cada sesión en estado ABIERTO, añadiendo sus series
    y cerrándola después cuando corresponde.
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
    active_workouts = (
        db.query(WorkoutModel)
        .filter(WorkoutModel.state.is_(True))
        .order_by(WorkoutModel.id.asc())
        .all()
    )
    if not active_clients or not active_workouts:
        return {"workout_sessions": 0, "workout_sets": 0}

    external_dynamic = [
        w for w in active_workouts
        if w.type == ExerciseType.DYNAMIC and not w.is_bodyweight
    ]
    bodyweight_dynamic = [
        w for w in active_workouts
        if w.type == ExerciseType.DYNAMIC and w.is_bodyweight
    ]
    isometrics = [w for w in active_workouts if w.type == ExerciseType.ISOMETRIC]

    existing_session_keys = {
        (s.user_id, s.title, s.session_date)
        for s in db.query(
            WorkoutSessionModel.user_id,
            WorkoutSessionModel.title,
            WorkoutSessionModel.session_date,
        ).all()
    }
    public_count_by_user: dict[int, int] = {}
    for s in db.query(WorkoutSessionModel.user_id).filter(WorkoutSessionModel.public.is_(True)).all():
        public_count_by_user[s.user_id] = public_count_by_user.get(s.user_id, 0) + 1

    today = date.today()
    inserted_sessions = 0
    inserted_sets = 0

    for user_idx, user in enumerate(active_clients):
        weight_entries = (
            db.query(WeightHistoryModel)
            .filter(WeightHistoryModel.user_id == user.id)
            .order_by(WeightHistoryModel.created_at.asc())
            .all()
        )
        weeks_with_meso = (
            db.query(TrainingWeekModel, MesocycleModel)
            .join(MesocycleModel, TrainingWeekModel.mesocycle_id == MesocycleModel.id)
            .filter(MesocycleModel.user_id == user.id)
            .order_by(TrainingWeekModel.start_date.asc(), TrainingWeekModel.week_order.asc())
            .all()
        )

        # Construir plan de sesiones para el usuario:
        # (week_id, title, session_date, should_close, want_public, variant, progression_step, observation)
        session_specs: list[tuple[int | None, str, date, bool, bool, int, int, str]] = []
        progression = 0

        for week, mesocycle in weeks_with_meso:
            if mesocycle.status == MesocycleStatus.PLANIFICADO:
                continue

            day_a = min(week.start_date + timedelta(days=1), week.end_date)
            day_b = min(week.start_date + timedelta(days=4), week.end_date)

            if mesocycle.status == MesocycleStatus.FINALIZADO:
                session_specs.append(
                    (
                        week.id,
                        f"Torso - Semana {week.week_order}",
                        day_a,
                        True,
                        week.week_order in (1, 4),
                        0,
                        progression,
                        "Buena progresión de cargas y control técnico.",
                    )
                )
                session_specs.append(
                    (
                        week.id,
                        f"Pierna y Core - Semana {week.week_order}",
                        day_b,
                        True,
                        week.week_order == 2,
                        1,
                        progression,
                        "Sensaciones sólidas manteniendo RIR objetivo.",
                    )
                )
                progression += 1
            elif mesocycle.status == MesocycleStatus.ACTIVO:
                if week.end_date < today:
                    session_specs.append(
                        (
                            week.id,
                            f"Fuerza Torso - Semana {week.week_order}",
                            day_a,
                            True,
                            True,
                            0,
                            progression,
                            "Primera semana del mesociclo activo completada.",
                        )
                    )
                    session_specs.append(
                        (
                            week.id,
                            f"Fuerza Pierna - Semana {week.week_order}",
                            day_b,
                            True,
                            False,
                            1,
                            progression,
                            "Buen ritmo de recuperación entre series.",
                        )
                    )
                    progression += 1
                elif week.start_date <= today <= week.end_date:
                    session_specs.append(
                        (
                            week.id,
                            f"Sesión en curso - Semana {week.week_order}",
                            today,
                            False,
                            False,
                            0,
                            progression,
                            "Sesión abierta para seguir registrando series.",
                        )
                    )
                else:
                    session_specs.append(
                        (
                            week.id,
                            f"Fuerza Torso - Semana {week.week_order}",
                            day_a,
                            False,
                            week.week_order == 3,
                            0,
                            progression + 1,
                            "Sesión planificada para la próxima semana del mesociclo activo.",
                        )
                    )
                    session_specs.append(
                        (
                            week.id,
                            f"Fuerza Pierna - Semana {week.week_order}",
                            day_b,
                            False,
                            False,
                            1,
                            progression + 1,
                            "Sesión planificada para la próxima semana del mesociclo activo.",
                        )
                    )
                    progression += 1

        # Añadir 1 sesión libre sin semana asociada (week_id = NULL) y pública
        freestyle_date = today - timedelta(days=3)
        session_specs.append(
            (
                None,
                "Sesión libre de calistenia y core",
                freestyle_date,
                True,
                True,
                2,
                max(1, progression),
                "Entrenamiento complementario fuera de mesociclo.",
            )
        )

        for (
            week_id,
            title,
            session_date,
            should_close,
            want_public,
            variant,
            step,
            observation,
        ) in session_specs:
            key = (user.id, title, session_date)
            if key in existing_session_keys:
                continue

            current_public = public_count_by_user.get(user.id, 0)
            is_public = want_public and current_public < MAX_PUBLIC_SESSIONS_PER_CLIENT

            bodyweight = _resolve_bodyweight_snapshot(weight_entries, session_date)
            session = WorkoutSessionModel(
                user_id=user.id,
                week_id=week_id,
                title=title,
                session_date=session_date,
                current_bodyweight_kg=bodyweight,
                observation=observation,
                created_at=datetime.combine(session_date, time(18, 0)),
                closed_at=None,
                public=is_public,
                status=SessionStatus.ABIERTO,
            )
            db.add(session)
            db.flush()

            exercises = _select_session_exercises(
                external_dynamic=external_dynamic,
                bodyweight_dynamic=bodyweight_dynamic,
                isometrics=isometrics,
                fallback_all=active_workouts,
                user_idx=user_idx,
                variant=variant,
            )

            for ex_order, workout in enumerate(exercises, start=1):
                for set_num in range(1, 4):
                    metrics = _build_set_metrics(
                        workout=workout,
                        bodyweight=bodyweight,
                        progression_step=step,
                        set_number=set_num,
                    )
                    if should_close:
                        completed = True
                    elif session_date > today:
                        completed = False
                    else:
                        completed = ex_order == 1 or set_num == 1
                    note = "Serie efectiva objetivo" if set_num == 3 else None
                    db.add(
                        WorkoutSetModel(
                            session_id=session.id,
                            exercise_id=workout.id,
                            exercise_order=ex_order,
                            set_number=set_num,
                            added_weight_kg=metrics["added_weight_kg"],
                            reps=metrics["reps"],
                            duration_second=metrics["duration_second"],
                            rir=metrics["rir"],
                            note=note,
                            effective_weight_kg=metrics["effective_weight_kg"],
                            one_rm_kg=metrics["one_rm_kg"],
                            one_rm_percentage=metrics["one_rm_percentage"],
                            volume_load=metrics["volume_load"],
                            completed=completed,
                        )
                    )
                    inserted_sets += 1

            db.flush()

            if should_close:
                session.status = SessionStatus.CERRADO
                session.closed_at = datetime.combine(session_date, time(19, 15))
                db.flush()

            existing_session_keys.add(key)
            if is_public:
                public_count_by_user[user.id] = current_public + 1
            inserted_sessions += 1

    if inserted_sessions or inserted_sets:
        db.commit()

    return {
        "workout_sessions": inserted_sessions,
        "workout_sets": inserted_sets,
    }
