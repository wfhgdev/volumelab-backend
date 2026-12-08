from typing import Optional

from sqlalchemy.orm import Session

from app.controllers._rate_controller_base import RateController, RateEntityConfig
from app.core.dependencies import AuditContext
from app.models.app_user_model import AppUserModel
from app.models.session_rate_model import SessionRateModel
from app.models.workout_session_model import WorkoutSessionModel
from app.schemas.session_rate_schema import SessionRateCreate, SessionRateUpdate

_session_rate_service = RateController(
    RateEntityConfig(
        rate_model=SessionRateModel,
        target_model=WorkoutSessionModel,
        fk_field="id_workout_session",
        audit_entity="session_rate",
        target_owner_attr="user_id",
        uq_constraint="uq_session_rate_user",
        fk_target_constraint="fk_session_rate_session",
        fk_target_table="workout_session",
        fk_user_constraint="fk_session_rate_user",
        chk_constraint="chk_session_rate",
        trigger_error_substr="no es pública",
        already_rated_msg=(
            "El usuario {owner_id} ya ha valorado la sesión {target_id}. "
            "Utilice el endpoint de actualización para modificar su puntuación."
        ),
        unique_violation_msg="El usuario ya ha valorado esta sesión de entrenamiento.",
        missing_target_fk_msg="La sesión de entrenamiento con id {target_id} no existe.",
        integrity_fallback_msg="Error de integridad al guardar la valoración de la sesión.",
        not_public_msg="La sesión {target_id} no es pública y no se puede valorar.",
        user_not_rated_msg="El usuario {user_id} no ha valorado la sesión {target_id}.",
        score_target_not_found_msg="Sesión con id {target_id} no encontrada",
    )
)


def create_session_rate(
    db: Session,
    session_rate: SessionRateCreate,
    current_user: AppUserModel | None = None,
    audit_context: AuditContext | None = None,
) -> SessionRateModel:
    """Crea una nueva valoración para una sesión de entrenamiento pública."""
    return _session_rate_service.create(
        db=db,
        payload=session_rate,
        current_user=current_user,
        audit_context=audit_context,
    )


def get_session_rates(
    db: Session,
    current_user: AppUserModel | None = None,
    skip: int = 0,
    limit: int = 100,
    id_workout_session: Optional[int] = None,
    user_id: Optional[int] = None,
) -> list[SessionRateModel]:
    """Obtiene una lista paginada de valoraciones de sesiones con filtros opcionales."""
    return _session_rate_service.get_list(
        db=db,
        current_user=current_user,
        skip=skip,
        limit=limit,
        target_id=id_workout_session,
        user_id=user_id,
    )


def get_session_rate_by_id(
    db: Session, rate_id: int, current_user: AppUserModel | None = None
) -> SessionRateModel:
    """Obtiene una valoración de sesión por su ID primario."""
    return _session_rate_service.get_by_id(
        db=db, rate_id=rate_id, current_user=current_user
    )


def get_session_rate_by_session_and_user(
    db: Session,
    id_workout_session: int,
    user_id: int,
    current_user: AppUserModel | None = None,
) -> SessionRateModel:
    """Obtiene la valoración que un usuario específico hizo a una sesión de entrenamiento."""
    return _session_rate_service.get_by_target_and_user(
        db=db,
        target_id=id_workout_session,
        user_id=user_id,
        current_user=current_user,
    )


def update_session_rate(
    db: Session,
    rate_id: int,
    session_rate_update: SessionRateUpdate,
    current_user: AppUserModel | None = None,
    audit_context: AuditContext | None = None,
) -> SessionRateModel:
    """Actualiza la puntuación de una valoración de sesión existente."""
    return _session_rate_service.update(
        db=db,
        rate_id=rate_id,
        rate_update=session_rate_update,
        current_user=current_user,
        audit_context=audit_context,
    )


def upsert_session_rate(
    db: Session,
    session_rate: SessionRateCreate,
    current_user: AppUserModel | None = None,
    audit_context: AuditContext | None = None,
) -> SessionRateModel:
    """Crea o actualiza la valoración de un usuario sobre una sesión (RN-18)."""
    return _session_rate_service.upsert(
        db=db,
        payload=session_rate,
        current_user=current_user,
        audit_context=audit_context,
    )


def delete_session_rate(
    db: Session,
    rate_id: int,
    current_user: AppUserModel | None = None,
    audit_context: AuditContext | None = None,
) -> None:
    """Elimina una valoración de sesión por su ID primario."""
    _session_rate_service.delete(
        db=db,
        rate_id=rate_id,
        current_user=current_user,
        audit_context=audit_context,
    )


def get_session_score(
    db: Session, id_workout_session: int, current_user: AppUserModel | None = None
) -> dict:
    """Obtiene la puntuación media y el total de votos para una sesión dada (v_session_score)."""
    return _session_rate_service.get_score(
        db=db, target_id=id_workout_session, current_user=current_user
    )
