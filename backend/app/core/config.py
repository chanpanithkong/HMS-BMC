from __future__ import annotations

from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "HMS-BMC Enterprise Hotel Management System"
    APP_ENV: str = "development"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = False

    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://hms:hms_dev_password@localhost:5432/hms_bmc"
    )
    DATABASE_SYNC_URL: str = Field(
        default="postgresql+psycopg://hms:hms_dev_password@localhost:5432/hms_bmc"
    )

    SECRET_KEY: str = Field(
        default="hms-bmc-dev-secret-key-change-in-production-32bytes"
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    IDLE_TIMEOUT_MINUTES: int = 30
    ABSOLUTE_SESSION_HOURS: int = 12
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"

    # Encryption key for guest PII (Fernet base64 32-byte key; derived from SECRET_KEY if unset)
    PII_ENCRYPTION_KEY: str = ""
    HMAC_KEY: str = "hms-bmc-dev-hmac-key-change-in-production"

    # MinIO / S3
    S3_ENDPOINT_URL: str = "http://localhost:9000"
    S3_PUBLIC_ENDPOINT_URL: str = "http://localhost:9000"
    S3_ACCESS_KEY: str = "minioadmin"
    S3_SECRET_KEY: str = "minioadmin123"
    S3_BUCKET: str = "hms-bmc-files"
    S3_REGION: str = "ap-southeast-1"
    MAX_UPLOAD_BYTES: int = 10 * 1024 * 1024  # 10 MB (NFR-SEC-015)

    # Backups
    BACKUP_DIR: str = "/backups"

    # Rate limits (NFR-SEC-008)
    RATE_LIMIT_LOGIN_PER_MIN: int = 10
    RATE_LIMIT_PORTAL_PER_MIN: int = 60
    RATE_LIMIT_API_PER_MIN: int = 300

    # Security policy (BR-039)
    MAX_FAILED_LOGINS: int = 5
    LOCKOUT_MINUTES: int = 15
    MIN_PASSWORD_LENGTH: int = 12

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8080,http://127.0.0.1:3000"

    # Integrations (optional webhooks/SMTP)
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASS: str = ""
    SMS_WEBHOOK_URL: str = ""
    PAYMENT_GATEWAY_WEBHOOK_SECRET: str = "dev-gateway-webhook-secret"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
