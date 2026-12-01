import pytest

from app.core.config import Settings

BASE_SETTINGS_KWARGS = {
    "APP_NAME": "VolumeLab Test",
    "APP_VERSION": "1.0.0",
    "APP_DESCRIPTION": "Test",
    "DB_HOST": "localhost",
    "DB_PORT": 5432,
    "DB_NAME": "volumelab",
    "DB_USER": "postgres",
    "DB_PASSWORD": "test-password",
    "DRIVER_NAME": "postgresql+psycopg",
    "SECRET_KEY": "test-secret-key",
}


def _build_settings(monkeypatch: pytest.MonkeyPatch, cors_value: str | None) -> Settings:
    for key, value in BASE_SETTINGS_KWARGS.items():
        monkeypatch.setenv(key, str(value))

    if cors_value is None:
        monkeypatch.delenv("CORS_ORIGINS", raising=False)
    else:
        monkeypatch.setenv("CORS_ORIGINS", cors_value)

    return Settings(_env_file=None)


def test_cors_origins_default(monkeypatch: pytest.MonkeyPatch):
    cfg = _build_settings(monkeypatch, None)
    assert cfg.CORS_ORIGINS == ["http://localhost:5173"]


def test_cors_origins_parses_json_list_with_spaces_slashes_and_empty(
    monkeypatch: pytest.MonkeyPatch,
):
    cfg = _build_settings(
        monkeypatch,
        '[" http://localhost:5173/ ", "", "https://volumelab-frontend-xi.vercel.app/"]',
    )
    assert cfg.CORS_ORIGINS == [
        "http://localhost:5173",
        "https://volumelab-frontend-xi.vercel.app",
    ]


def test_cors_origins_parses_comma_separated_with_spaces_slashes_and_empty(
    monkeypatch: pytest.MonkeyPatch,
):
    cfg = _build_settings(
        monkeypatch,
        " http://localhost:5173/ , , https://volumelab-frontend-xi.vercel.app/ , ",
    )
    assert cfg.CORS_ORIGINS == [
        "http://localhost:5173",
        "https://volumelab-frontend-xi.vercel.app",
    ]


@pytest.mark.parametrize("empty_value", ["", "   ", " , , ", "[]", '["", "   ", "/"]'])
def test_cors_origins_empty_values_return_empty_list(
    monkeypatch: pytest.MonkeyPatch, empty_value: str
):
    cfg = _build_settings(monkeypatch, empty_value)
    assert cfg.CORS_ORIGINS == []
