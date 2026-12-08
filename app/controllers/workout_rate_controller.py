from typing import Optional

from sqlalchemy.orm import Session

from app.controllers._rate_controller_base import RateController, RateEntityConfig
from app.core.dependencies import AuditContext
from app.models.app_user_model import AppUserModel
from app.models.workout_model import WorkoutModel
from app.models.workout_rate_model import WorkoutRateModel
from app.schemas.workout_rate_schema import WorkoutRateCreate, WorkoutRateUpdate

_workout_rate_service = RateController(
    RateEntityConfig(
        rate_model=WorkoutRateModel,
        target_model=WorkoutModel,
        fk_field="id_workout",
        audit_entity="workout_rate",
        target_owner_attr="created_by",
        uq_constraint="uq_workout_rate_user",
        fk_target_constraint="fk_workout_rate_workout",
        fk_target_table="workout",
        fk_user_constraint="fk_workout_rate_user",
        chk_constraint="chk_workout_rate",
        trigger_error_substr="debe ser público y estar activo",
        already_rated_msg=(
            "El usuario {owner_id} ya ha valorado el ejercicio {target_id}. "
            "Utilice el endpoint de actualización para modificar su puntuación."
        ),
        unique_violation_msg="El usuario ya ha valorado este ejercicio.",
        missing_target_fk_msg="El ejercicio con id {target_id} no existe.",
        integrity_fallback_msg="Error de integridad al guardar la valoración.",
        not_public_msg="El ejercicio {target_id} debe ser público y estar activo para valorarlo.",
        user_not_rated_msg="El usuario {user_id} no ha valorado el ejercicio {target_id}.",
        score_target_not_found_msg="Ejercicio con id {target_id} no encontrado",
    )
)


def create_workout_rate(
    db: Session,
    workout_rate: WorkoutRateCreate,
    current_user: AppUserModel | None = None,
    audit_context: AuditContext | None = None,
) -> WorkoutRateModel:
    """Crea una nueva valoración para un ejercicio público y activo."""
    return _workout_rate_service.create(
        db=db,
        payload=workout_rate,
        current_user=current_user,
        audit_context=audit_context,
    )


def get_workout_rates(
    db: Session,
    current_user: AppUserModel | None = None,
    skip: int = 0,
    limit: int = 100,
    id_workout: Optional[int] = None,
    user_id: Optional[int] = None,
) -> list[WorkoutRateModel]:
    """Obtiene una lista paginada de valoraciones con filtros opcionales."""
    return _workout_rate_service.get_list(
        db=db,
        current_user=current_user,
        skip=skip,
        limit=limit,
        target_id=id_workout,
        user_id=user_id,
    )


def get_workout_rate_by_id(
    db: Session, rate_id: int, current_user: AppUserModel | None = None
) -> WorkoutRateModel:
    """Obtiene una valoración por su ID primario."""
    return _workout_rate_service.get_by_id(
        db=db, rate_id=rate_id, current_user=current_user
    )


def get_workout_rate_by_workout_and_user(
    db: Session,
    id_workout: int,
    user_id: int,
    current_user: AppUserModel | None = None,
) -> WorkoutRateModel:
    """Obtiene la valoración que un usuario específico hizo a un ejercicio."""
    return _workout_rate_service.get_by_target_and_user(
        db=db,
        target_id=id_workout,
        user_id=user_id,
        current_user=current_user,
    )


def update_workout_rate(
    db: Session,
    rate_id: int,
    workout_rate_update: WorkoutRateUpdate,
    current_user: AppUserModel | None = None,
    audit_context: AuditContext | None = None,
) -> WorkoutRateModel:
    """Actualiza la puntuación de una valoración existente."""
    return _workout_rate_service.update(
        db=db,
        rate_id=rate_id,
        rate_update=workout_rate_update,
        current_user=current_user,
        audit_context=audit_context,
    )


def upsert_workout_rate(
    db: Session,
    workout_rate: WorkoutRateCreate,
    current_user: AppUserModel | None = None,
    audit_context: AuditContext | None = None,
) -> WorkoutRateModel:
    """Crea o actualiza la valoración de un usuario sobre un ejercicio (RN-18: 1 voto por usuario y recurso actualizable)."""
    return _workout_rate_service.upsert(
        db=db,
        payload=workout_rate,
        current_user=current_user,
        audit_context=audit_context,
    )


def delete_workout_rate(
    db: Session,
    rate_id: int,
    current_user: AppUserModel | None = None,
    audit_context: AuditContext | None = None,
) -> None:
    """Elimina una valoración por su ID primario."""
    _workout_rate_service.delete(
        db=db,
        rate_id=rate_id,
        current_user=current_user,
        audit_context=audit_context,
    )


def get_workout_score(
    db: Session, id_workout: int, current_user: AppUserModel | None = None
) -> dict:
    """Obtiene la puntuación media y el total de votos para un ejercicio dado (v_workout_score)."""
    return _workout_rate_service.get_score(
        db=db, target_id=id_workout, current_user=current_user
    )
