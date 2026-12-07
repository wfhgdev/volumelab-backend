from datetime import date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.app_user_model import UserGender
from app.schemas.app_user_schema import AppUserBase, AppUserResponse


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=150)
    lastname: str | None = Field(default=None, max_length=150)
    email: str = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)
    birth_date: date | None = None
    gender: UserGender | None = None
    height_cm: int | None = Field(default=None, ge=50, le=300)
    initial_weight_kg: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=6,
        decimal_places=2,
    )

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return AppUserBase.validate_email(value)

    @field_validator("birth_date")
    @classmethod
    def validate_birth_date(cls, value: date | None) -> date | None:
        return AppUserBase.validate_birth_date(value)

    @field_validator("initial_weight_kg", mode="before")
    @classmethod
    def validate_initial_weight_not_bool(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("initial_weight_kg debe ser un número válido")
        return value


class RegisterResponse(AppUserResponse):
    initial_weight_kg: Decimal | None = None


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
