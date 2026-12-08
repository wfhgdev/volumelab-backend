import json
from typing import Annotated, Any

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str
    APP_VERSION: str
    APP_DESCRIPTION: str

    DB_HOST: str
    DB_PORT: int
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str
    DRIVER_NAME: str

    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    CORS_ORIGINS: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    DB_ECHO: bool = False

    ADMIN_EMAIL: str = "admin@volumelab.com"
    ADMIN_PASSWORD: str = "Admin1234!"

    CLOUDINARY_CLOUD_NAME: str | None = None
    CLOUDINARY_API_KEY: str | None = None
    CLOUDINARY_API_SECRET: str | None = None
    CLOUDINARY_UPLOAD_FOLDER: str = "volumelab/workouts"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> list[str]:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                parsed = json.loads(stripped)
                if not isinstance(parsed, list):
                    raise ValueError("CORS_ORIGINS debe ser una lista JSON de orígenes")
                items = parsed
            else:
                items = stripped.split(",")
        elif isinstance(value, (list, tuple, set)):
            items = value
        else:
            raise ValueError("CORS_ORIGINS debe ser una lista o una cadena separada por comas")

        return [
            cleaned
            for item in items
            if item is not None and (cleaned := str(item).strip().rstrip("/"))
        ]

    @property
    def database_url(self) -> str:
        return (
            f"{self.DRIVER_NAME}://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
