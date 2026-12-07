import random
from collections import defaultdict

from sqlalchemy import text
from sqlalchemy.orm import Session

from seeders.factories.workout_rate_factory import make_workout_rate

DEFAULT_WORKOUT_RATES_PER_USER = 10


def seed_workout_rates(db: Session, per_user: int = DEFAULT_WORKOUT_RATES_PER_USER) -> int:
    """
    Puebla hasta `per_user` valoraciones aleatorias de ejercicios públicos y activos por cada usuario,
    respetando la restricción de unicidad (uq_workout_rate_user) y el trigger de validación.
    """
    if per_user <= 0:
        return 0

    public_workouts = db.execute(
        text("SELECT id FROM workout WHERE public = TRUE AND state = TRUE")
    ).scalars().all()
    users = db.execute(text("SELECT id FROM app_user")).scalars().all()

    if not public_workouts or not users:
        return 0

    existing_rows = db.execute(
        text("SELECT id_workout, user_id FROM workout_rate")
    ).all()
    rated_by_user: dict[int, set[int]] = defaultdict(set)
    for w_id, u_id in existing_rows:
        rated_by_user[u_id].add(w_id)

    inserted = 0
    for u_id in users:
        already_rated = rated_by_user[u_id]
        remaining = per_user - len(already_rated)
        if remaining <= 0:
            continue

        available = [w_id for w_id in public_workouts if w_id not in already_rated]
        if not available:
            continue

        chosen_workouts = random.sample(available, min(remaining, len(available)))
        for w_id in chosen_workouts:
            db.add(make_workout_rate(id_workout=w_id, user_id=u_id))
            inserted += 1

    if inserted > 0:
        db.commit()
    return inserted
