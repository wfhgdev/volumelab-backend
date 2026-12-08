import random
from collections import defaultdict

from sqlalchemy import text
from sqlalchemy.orm import Session

from seeders.factories.session_rate_factory import make_session_rate

DEFAULT_SESSION_RATES_PER_USER = 10


def seed_session_rates(db: Session, per_user: int = DEFAULT_SESSION_RATES_PER_USER) -> int:
    """
    Puebla hasta `per_user` valoraciones aleatorias de sesiones públicas por cada usuario,
    respetando la restricción de unicidad (uq_session_rate_user) y el trigger de validación.
    """
    if per_user <= 0:
        return 0

    public_sessions = db.execute(
        text("SELECT id FROM workout_session WHERE public = TRUE")
    ).scalars().all()
    users = db.execute(text("SELECT id FROM app_user")).scalars().all()

    if not public_sessions or not users:
        return 0

    existing_rows = db.execute(
        text("SELECT id_workout_session, user_id FROM session_rate")
    ).all()
    rated_by_user: dict[int, set[int]] = defaultdict(set)
    for s_id, u_id in existing_rows:
        rated_by_user[u_id].add(s_id)

    inserted = 0
    for u_id in users:
        already_rated = rated_by_user[u_id]
        remaining = per_user - len(already_rated)
        if remaining <= 0:
            continue

        available = [s_id for s_id in public_sessions if s_id not in already_rated]
        if not available:
            continue

        chosen_sessions = random.sample(available, min(remaining, len(available)))
        for s_id in chosen_sessions:
            db.add(make_session_rate(id_workout_session=s_id, user_id=u_id))
            inserted += 1

    if inserted > 0:
        db.commit()
    return inserted
