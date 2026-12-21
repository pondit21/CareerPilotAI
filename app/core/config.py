from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CAREERPILOT_",
        env_file=".env",
        env_file_encoding="utf-8",
    )

    app_name: str = "CareerPilot AI"
    app_version: str = "0.1.0"
    api_v1_prefix: str = "/api/v1"
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/careerpilot",
        validation_alias=AliasChoices(
            "CAREERPILOT_DATABASE_URL",
            "DATABASE_URL",
        ),
    )
    jwt_secret_key: str = Field(
        default="dev-only-change-this-secret-key-before-deployment",
        validation_alias=AliasChoices(
            "CAREERPILOT_JWT_SECRET_KEY",
            "JWT_SECRET_KEY",
        ),
    )
    access_token_expire_minutes: int = 30
    upload_dir: Path = Path("uploads")
    max_resume_size_bytes: int = 5 * 1024 * 1024
    recruiter_invite_code: str = ""
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


settings = Settings()
