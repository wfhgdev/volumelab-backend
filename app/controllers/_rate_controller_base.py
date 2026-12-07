from dataclasses import dataclass
from typing import Any, Optional

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from app.controllers.audit_controller import record_audit_event
from app.core.dependencies import AuditContext
from app.core.permissions import ensure_owner_or_admin, is_admin, resolve_owner_id
from app.models.app_user_model import AppUserModel
from app.models.audit_model import AuditAction


@dataclass(frozen=True)
class RateEntityConfig:
    rate_model: type[Any]
    target_model: type[Any]
    fk_field: str
    audit_entity: str
    target_owner_attr: str
    uq_constraint: str
    fk_target_constraint: str
    fk_target_table: str
    fk_user_constraint: str
    chk_constraint: str
    trigger_error_substr: str
    already_rated_msg: str
    unique_violation_msg: str
    missing_target_fk_msg: str
    integrity_fallback_msg: str
    not_public_msg: str
    user_not_rated_msg: str
    score_target_not_found_msg: str


class RateController:
    """Implementación compartida para controladores CRUD de valoraciones."""

    def __init__(self, config: RateEntityConfig) -> None:
        self.cfg = config

    def _fk_col(self):
        return getattr(self.cfg.rate_model, self.cfg.fk_field)

    def _target_id(self, payload: Any) -> int:
        return getattr(payload, self.cfg.fk_field)

    def create(
        self,
        db: Session,
        payload: Any,
        current_user: AppUserModel | None = None,
        audit_context: AuditContext | None = None,
    ) -> Any:
        owner_id = (
            resolve_owner_id(current_user, payload.user_id)
            if current_user
            else payload.user_id
        )
        target_id = self._target_id(payload)

        existing_rate = (
            db.query(self.cfg.rate_model)
            .filter(
                self._fk_col() == target_id,
                self.cfg.rate_model.user_id == owner_id,
            )
            .first()
        )
        if existing_rate is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=self.cfg.already_rated_msg.format(
                    owner_id=owner_id, target_id=target_id
                ),
            )

        db_rate = self.cfg.rate_model(
            **{self.cfg.fk_field: target_id},
            user_id=owner_id,
            rate=payload.rate,
        )

        try:
            db.add(db_rate)
            db.flush()
            if audit_context is not None:
                record_audit_event(
                    db,
                    self.cfg.audit_entity,
                    str(db_rate.id),
                    AuditAction.INSERT,
                    audit_context,
                )
            db.commit()
            db.refresh(db_rate)
            return db_rate
        except IntegrityError as exc:
            db.rollback()
            orig = getattr(exc, "orig", None)
            error_msg = str(orig) if orig is not None else str(exc)
            lowered = error_msg.lower()
            if self.cfg.uq_constraint in lowered or "unique" in lowered:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=self.cfg.unique_violation_msg,
                )
            if self.cfg.fk_target_constraint in lowered or self.cfg.fk_target_table in lowered:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=self.cfg.missing_target_fk_msg.format(target_id=target_id),
                )
            if self.cfg.fk_user_constraint in lowered or "app_user" in lowered:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"El usuario con id {owner_id} no existe.",
                )
            if self.cfg.chk_constraint in lowered or "check" in lowered:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="La puntuación debe estar comprendida entre 1 y 5.",
                )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=self.cfg.integrity_fallback_msg,
            )
        except DBAPIError as exc:
            db.rollback()
            orig = getattr(exc, "orig", None)
            error_msg = str(orig) if orig is not None else str(exc)
            if self.cfg.trigger_error_substr in error_msg.lower():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=self.cfg.not_public_msg.format(target_id=target_id),
                )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Error en base de datos: {error_msg}",
            )

    def get_list(
        self,
        db: Session,
        current_user: AppUserModel | None = None,
        skip: int = 0,
        limit: int = 100,
        target_id: Optional[int] = None,
        user_id: Optional[int] = None,
    ) -> list[Any]:
        query = db.query(self.cfg.rate_model)

        if current_user and not is_admin(current_user):
            query = query.filter(self.cfg.rate_model.user_id == current_user.id)
        elif user_id is not None:
            query = query.filter(self.cfg.rate_model.user_id == user_id)

        if target_id is not None:
            query = query.filter(self._fk_col() == target_id)

        return (
            query.order_by(self.cfg.rate_model.id.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_by_id(
        self, db: Session, rate_id: int, current_user: AppUserModel | None = None
    ) -> Any:
        db_rate = (
            db.query(self.cfg.rate_model)
            .filter(self.cfg.rate_model.id == rate_id)
            .first()
        )
        if db_rate is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Valoración con id {rate_id} no encontrada.",
            )
        if current_user:
            ensure_owner_or_admin(current_user, db_rate.user_id, is_private=True)
        return db_rate

    def get_by_target_and_user(
        self,
        db: Session,
        target_id: int,
        user_id: int,
        current_user: AppUserModel | None = None,
    ) -> Any:
        if current_user and not is_admin(current_user) and user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=self.cfg.user_not_rated_msg.format(
                    user_id=user_id, target_id=target_id
                ),
            )

        db_rate = (
            db.query(self.cfg.rate_model)
            .filter(
                self._fk_col() == target_id,
                self.cfg.rate_model.user_id == user_id,
            )
            .first()
        )
        if db_rate is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=self.cfg.user_not_rated_msg.format(
                    user_id=user_id, target_id=target_id
                ),
            )
        return db_rate

    def update(
        self,
        db: Session,
        rate_id: int,
        rate_update: Any,
        current_user: AppUserModel | None = None,
        audit_context: AuditContext | None = None,
    ) -> Any:
        db_rate = self.get_by_id(db, rate_id, current_user)
        db_rate.rate = rate_update.rate
        try:
            db.flush()
            if audit_context is not None:
                record_audit_event(
                    db,
                    self.cfg.audit_entity,
                    str(db_rate.id),
                    AuditAction.UPDATE,
                    audit_context,
                )
            db.commit()
            db.refresh(db_rate)
            return db_rate
        except DBAPIError as exc:
            db.rollback()
            orig = getattr(exc, "orig", None)
            error_msg = str(orig) if orig is not None else str(exc)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Error al actualizar la valoración: {error_msg}",
            )

    def upsert(
        self,
        db: Session,
        payload: Any,
        current_user: AppUserModel | None = None,
        audit_context: AuditContext | None = None,
    ) -> Any:
        owner_id = (
            resolve_owner_id(current_user, payload.user_id)
            if current_user
            else payload.user_id
        )
        target_id = self._target_id(payload)

        existing_rate = (
            db.query(self.cfg.rate_model)
            .filter(
                self._fk_col() == target_id,
                self.cfg.rate_model.user_id == owner_id,
            )
            .first()
        )

        if existing_rate is not None:
            existing_rate.rate = payload.rate
            if audit_context is not None:
                record_audit_event(
                    db,
                    self.cfg.audit_entity,
                    str(existing_rate.id),
                    AuditAction.UPDATE,
                    audit_context,
                )
            db.commit()
            db.refresh(existing_rate)
            return existing_rate

        return self.create(
            db=db,
            payload=payload,
            current_user=current_user,
            audit_context=audit_context,
        )

    def delete(
        self,
        db: Session,
        rate_id: int,
        current_user: AppUserModel | None = None,
        audit_context: AuditContext | None = None,
    ) -> None:
        db_rate = self.get_by_id(db, rate_id, current_user)
        record_id = str(db_rate.id)
        db.delete(db_rate)
        if audit_context is not None:
            record_audit_event(
                db, self.cfg.audit_entity, record_id, AuditAction.DELETE, audit_context
            )
        db.commit()

    def get_score(
        self,
        db: Session,
        target_id: int,
        current_user: AppUserModel | None = None,
    ) -> dict:
        target = db.get(self.cfg.target_model, target_id)
        if not target:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=self.cfg.score_target_not_found_msg.format(target_id=target_id),
            )
        target_owner_id = getattr(target, self.cfg.target_owner_attr)
        if (
            current_user
            and not is_admin(current_user)
            and target_owner_id != current_user.id
            and not target.public
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=self.cfg.score_target_not_found_msg.format(target_id=target_id),
            )

        result = (
            db.query(
                func.coalesce(
                    func.round(func.avg(self.cfg.rate_model.rate), 2), 0.0
                ).label("avg_rate"),
                func.count(self.cfg.rate_model.id).label("total_rates"),
            )
            .filter(self._fk_col() == target_id)
            .one()
        )

        return {
            self.cfg.fk_field: target_id,
            "avg_rate": float(result.avg_rate),
            "total_rates": int(result.total_rates),
        }
