import argparse

from app.core.database_connection import SessionLocal
from seeders.admin_seeder import seed_admin
from seeders.audit_seeder import seed_audits
from seeders.catalog_seeder import seed_catalog
from seeders.planning_seeder import seed_planning
from seeders.session_rate_seeder import DEFAULT_SESSION_RATES_PER_USER, seed_session_rates
from seeders.training_seeder import seed_training
from seeders.user_seeder import seed_users
from seeders.weight_history_seeder import seed_weight_history
from seeders.workout_rate_seeder import DEFAULT_WORKOUT_RATES_PER_USER, seed_workout_rates

ENTITY_CHOICES = [
    "admin",
    "users",
    "catalog",
    "weight_history",
    "planning",
    "training",
    "session_rate",
    "workout_rate",
    "audit",
    "all",
]


def main():
    parser = argparse.ArgumentParser(description="Poblador de base de datos para VolumeLab")
    parser.add_argument(
        "--count",
        type=int,
        default=None,
        help="Número de registros por usuario en valoraciones (por defecto 10)",
    )
    parser.add_argument(
        "--entity",
        type=str,
        default="all",
        choices=ENTITY_CHOICES,
        help="Entidad a poblar",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        if args.entity in ["admin", "all"]:
            admin = seed_admin(db)
            if admin is not None:
                print(f"Seeded admin user: {admin.email}")
            else:
                print("Admin user already exists")

        if args.entity in ["users", "all"]:
            count_users = seed_users(db)
            print(f"Seeded {count_users} demo users in app_user")

        if args.entity in ["catalog", "all"]:
            stats = seed_catalog(db)
            print(
                f"Seeded catalog: {stats['muscle_groups']} muscle_groups, "
                f"{stats['workouts']} workouts, "
                f"{stats['updated_workout_images']} updated_workout_images, "
                f"{stats['muscle_workouts']} muscle_workouts"
            )

        if args.entity in ["weight_history", "all"]:
            count_weights = seed_weight_history(db)
            print(f"Seeded {count_weights} records for weight_history")

        if args.entity in ["planning", "all"]:
            stats = seed_planning(db)
            print(
                f"Seeded planning: {stats['mesocycles']} mesocycles, "
                f"{stats['training_weeks']} training_weeks"
            )

        if args.entity in ["training", "all"]:
            stats = seed_training(db)
            print(
                f"Seeded training: {stats['workout_sessions']} workout_sessions, "
                f"{stats['workout_sets']} workout_sets"
            )

        if args.entity in ["session_rate", "all"]:
            per_user = args.count if args.count is not None else DEFAULT_SESSION_RATES_PER_USER
            count_rates = seed_session_rates(db, per_user=per_user)
            print(f"Seeded {count_rates} records for session_rate")

        if args.entity in ["workout_rate", "all"]:
            per_user = args.count if args.count is not None else DEFAULT_WORKOUT_RATES_PER_USER
            count_rates = seed_workout_rates(db, per_user=per_user)
            print(f"Seeded {count_rates} records for workout_rate")

        if args.entity in ["audit", "all"]:
            count_audits = seed_audits(db)
            print(f"Seeded {count_audits} records for audit")
    finally:
        db.close()


if __name__ == "__main__":
    main()
