from datetime import date, datetime
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.app_user_model import RoleUser, UserGender, UserStatus

_NON_NULLABLE_UPDATE_FIELDS = ("name", "email", "password", "role", "status")


class AppUserBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str = Field(min_length=1, max_length=150)
    lastname: str | None = Field(default=None, max_length=150)
    email: str = Field(max_length=255)
    birth_date: date | None = None
    gender: UserGender | None = None
    height_cm: int | None = Field(default=None, ge=50, le=300)
    role: RoleUser = RoleUser.CLIENTE
    status: UserStatus = UserStatus.ACTIVO

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", cleaned):
            raise ValueError("email no tiene un formato válido")
        return cleaned.lower()

    @field_validator("birth_date")
    @classmethod
    def validate_birth_date(cls, value: date | None) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("birth_date no puede ser posterior a la fecha actual")
        return value


class AppUserCreate(AppUserBase):
    password: str = Field(min_length=8, max_length=128)


class AppUserUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str | None = Field(default=None, min_length=1, max_length=150)
    lastname: str | None = Field(default=None, max_length=150)
    email: str | None = Field(default=None, max_length=255)
    password: str | None = Field(default=None, min_length=8, max_length=128)
    birth_date: date | None = None
    gender: UserGender | None = None
    height_cm: int | None = Field(default=None, ge=50, le=300)
    role: RoleUser | None = None
    status: UserStatus | None = None

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", cleaned):
            raise ValueError("email no tiene un formato válido")
        return cleaned.lower()

    @field_validator("birth_date")
    @classmethod
    def validate_birth_date(cls, value: date | None) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("birth_date no puede ser posterior a la fecha actual")
        return value

    @model_validator(mode="after")
    def validate_non_nullable_fields(self) -> "AppUserUpdate":
        for field_name in _NON_NULLABLE_UPDATE_FIELDS:
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} no puede ser nulo")
        return self


class AppUserResponse(AppUserBase):
    id: int
    created_at: datetime
