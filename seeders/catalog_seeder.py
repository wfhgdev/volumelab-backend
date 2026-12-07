import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.app_user_model import AppUserModel, RoleUser
from app.models.muscle_group_model import MuscleGroupModel
from app.models.muscle_workout_model import MuscleRole, MuscleWorkoutModel
from app.models.workout_model import ExerciseType, WorkoutModel
from seeders.admin_seeder import seed_admin

CATALOG_PATH = Path(__file__).resolve().parent / "data" / "repdb_catalog.json"


def _resolve_admin(db: Session) -> AppUserModel:
    admin = (
        db.query(AppUserModel)
        .filter(AppUserModel.role == RoleUser.ADMIN)
        .order_by(AppUserModel.id.asc())
        .first()
    )
    if admin is not None:
        return admin
    created = seed_admin(db)
    if created is None:
        raise RuntimeError("No se encontró ni pudo crearse un usuario ADMIN para poblar el catálogo.")
    return created


def seed_catalog(db: Session, catalog_path: Path = CATALOG_PATH) -> dict[str, int]:
    """
    Puebla de forma idempotente las tablas muscle_group, workout y muscle_workout
    a partir del catálogo adaptado de RepDB (https://repdb.co).
    """
    admin = _resolve_admin(db)

    with catalog_path.open(encoding="utf-8") as f:
        catalog = json.load(f)

    existing_groups = {mg.name: mg for mg in db.query(MuscleGroupModel).all()}
    inserted_groups = 0
    for item in catalog["muscle_groups"]:
        name = item["name"].strip()
        if name not in existing_groups:
            mg = MuscleGroupModel(
                name=name,
                description=item.get("description"),
                created_by=admin.id,
            )
            db.add(mg)
            existing_groups[name] = mg
            inserted_groups += 1

    db.flush()

    existing_workouts = {w.name: w for w in db.query(WorkoutModel).all()}
    inserted_workouts = 0
    updated_workout_images = 0
    for item in catalog["workouts"]:
        name = item["name"].strip()
        if name not in existing_workouts:
            workout = WorkoutModel(
                name=name,
                description=item.get("description"),
                type=ExerciseType(item["type"]),
                is_bodyweight=bool(item["is_bodyweight"]),
                allow_positive_ballast=bool(item["allow_positive_ballast"]),
                allow_negative_ballast=bool(item["allow_negative_ballast"]),
                public=bool(item.get("public", True)),
                state=bool(item.get("state", True)),
                image_start_url=item.get("image_start_url"),
                image_end_url=item.get("image_end_url"),
                created_by=admin.id,
            )
            db.add(workout)
            existing_workouts[name] = workout
            inserted_workouts += 1
        else:
            workout = existing_workouts[name]
            changed = False
            if workout.image_start_url is None and item.get("image_start_url"):
                workout.image_start_url = item["image_start_url"]
                changed = True
            if workout.image_end_url is None and item.get("image_end_url"):
                workout.image_end_url = item["image_end_url"]
                changed = True
            if changed:
                updated_workout_images += 1

    db.flush()

    existing_links = {
        (mw.workout_id, mw.muscle_group_id)
        for mw in db.query(MuscleWorkoutModel.workout_id, MuscleWorkoutModel.muscle_group_id).all()
    }
    inserted_links = 0
    for item in catalog["workouts"]:
        workout = existing_workouts[item["name"].strip()]
        for muscle in item["muscles"]:
            mg = existing_groups[muscle["muscle_group"].strip()]
            key = (workout.id, mg.id)
            if key not in existing_links:
                db.add(
                    MuscleWorkoutModel(
                        workout_id=workout.id,
                        muscle_group_id=mg.id,
                        muscle_role=MuscleRole(muscle["muscle_role"]),
                        weighing=int(muscle["weighing"]),
                    )
                )
                existing_links.add(key)
                inserted_links += 1

    if inserted_groups or inserted_workouts or updated_workout_images or inserted_links:
        db.commit()

    return {
        "muscle_groups": inserted_groups,
        "workouts": inserted_workouts,
        "updated_workout_images": updated_workout_images,
        "muscle_workouts": inserted_links,
    }
