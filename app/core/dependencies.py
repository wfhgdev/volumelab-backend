from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session

from app.core.database_connection import get_db
from app.core.exceptions import (
    ExpiredTokenException,
    InvalidTokenException,
    MissingTokenException,
    PermissionDeniedException,
)
from app.core.security import decode_access_token
from app.models.app_user_model import AppUserModel, RoleUser, UserStatus

security_scheme = HTTPBearer(
    auto_error=False,
    description="Introduzca el token Bearer JWT",
)


@dataclass(frozen=True)
class AuditContext:
    user_id: int | None
    endpoint: str


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> AppUserModel:
    if credentials is None or not credentials.credentials:
        raise MissingTokenException()

    token = credentials.credentials
    try:
        payload = decode_access_token(token)
        user_id_str = payload.get("sub")
        if not user_id_str:
            raise InvalidTokenException()
        user_id = int(user_id_str)
    except jwt.ExpiredSignatureError:
        raise ExpiredTokenException() from None
    except (jwt.PyJWTError, ValueError):
        raise InvalidTokenException() from None

    user = db.get(AppUserModel, user_id)
    if user is None:
        raise InvalidTokenException(detail="Usuario no encontrado")

    if user.status != UserStatus.ACTIVO:
        raise InvalidTokenException(detail="Usuario no activo o bloqueado")

    return user


def require_admin(
    current_user: Annotated[AppUserModel, Depends(get_current_user)],
) -> AppUserModel:
    if current_user.role != RoleUser.ADMIN:
        raise PermissionDeniedException(detail="Acceso restringido a administradores")
    return current_user


def get_audit_context(
    request: Request,
    current_user: Annotated[AppUserModel, Depends(get_current_user)],
) -> AuditContext:
    endpoint = f"{request.method} {request.url.path}"[:255]
    return AuditContext(user_id=current_user.id, endpoint=endpoint)
