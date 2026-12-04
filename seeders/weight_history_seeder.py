from datetime import date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.app_user_model import AppUserModel
from app.models.weight_history_model import WeightHistoryModel

BASE_WEIGHTS_BY_EMAIL: dict[str, Decimal] = {
    "admin@volumelab.com": Decimal("76.00"),
    "carlos.mendez@volumelab.com": Decimal("78.50"),
    "laura.sanchez@volumelab.com": Decimal("61.80"),
    "diego.navarro@volumelab.com": Decimal("85.40"),
    "sofia.ruiz@volumelab.com": Decimal("57.60"),
    "alex.torres@volumelab.com": Decimal("72.20"),
    "bloqueado@volumelab.com": Decimal("80.00"),
}

# Variaciones cronológicas realistas (6 mediciones repartidas en las últimas 10 semanas)
WEIGHT_DELTAS: tuple[tuple[int, Decimal], ...] = (
    (70, Decimal("0.00")),
    (56, Decimal("0.35")),
    (42, Decimal("0.60")),
    (28, Decimal("0.90")),
    (14, Decimal("1.15")),
    (2, Decimal("1.30")),
)


def seed_weight_history(db: Session) -> int:
    """
    Puebla de forma idempotente el histórico cronológico de peso corporal (weight_history)
    para cada usuario que todavía no tenga registros.
    """
    users = db.query(AppUserModel).order_by(AppUserModel.id.asc()).all()
    if not users:
        return 0

    users_with_history = {
        user_id
        for (user_id,) in db.query(WeightHistoryModel.user_id).distinct().all()
    }

    today = date.today()
    inserted = 0
    for idx, user in enumerate(users):
        if user.id in users_with_history:
            continue

        base_weight = BASE_WEIGHTS_BY_EMAIL.get(
            user.email.lower(),
            Decimal("70.00") + Decimal(idx % 10),
        )
        # Alternar tendencia ligera (volumen / definición) entre usuarios
        direction = Decimal("1") if idx % 2 == 0 else Decimal("-1")

        for days_ago, delta in WEIGHT_DELTAS:
            weight_kg = (base_weight + direction * delta).quantize(Decimal("0.01"))
            if weight_kg <= 0:
                weight_kg = Decimal("50.00")
            entry_date = today - timedelta(days=days_ago)
            db.add(
                WeightHistoryModel(
                    user_id=user.id,
                    weight_kg=weight_kg,
                    created_at=datetime.combine(entry_date, time(8, 30)),
                )
            )
            inserted += 1

    if inserted > 0:
        db.commit()
    return inserted
