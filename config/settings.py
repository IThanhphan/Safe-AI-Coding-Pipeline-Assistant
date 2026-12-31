from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """
    Central application configuration.

    All values are loaded from environment variables
    or the .env file.
    """

    # ==========================================
    # APPLICATION CONFIGURATION
    # ==========================================

    APP_NAME: str = "SAFE AI Coding Assistant"
    APP_ENV: str = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # ==========================================
    # DATABASE CONFIGURATION
    # ==========================================

    DATABASE_URL: str = "sqlite:///./safe_ai.db"

    # ==========================================
    # PIPELINE CONFIGURATION
    # ==========================================

    MAX_INPUT_LENGTH: int = Field(default=10000, gt=0)
    MAX_RETRY: int = Field(default=2, ge=0, le=5)
    PIPELINE_TIMEOUT: int = Field(default=120, gt=0)

    # ==========================================
    # SECURITY CONFIGURATION
    # ==========================================

    ENABLE_REDACTION: bool = True
    ENABLE_SAFETY_CHECK: bool = True

    # True: Block requests containing sensitive data.
    # False: Redact sensitive data and continue.
    BLOCK_ON_SENSITIVE_INPUT: bool = False

    # ==========================================
    # PROMPT CONFIGURATION
    # ==========================================

    PROMPT_VERSION: str = "v1"
    PROMPT_DIR: str = "prompts"

    SCHEMA_PATH: str = "schemas/response_schema.json"

    # ==========================================
    # AUDIT CONFIGURATION
    # ==========================================

    ENABLE_AUDIT: bool = True

    AUDIT_DIR: str = "reports/audit"
    REPORT_DIR: str = "reports/pipeline_runs"

    # ==========================================
    # PYDANTIC SETTINGS
    # ==========================================

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
        validate_default=True,
    )

    # ==========================================
    # PATH PROPERTIES
    # ==========================================

    @property
    def project_root(self) -> Path:
        return BASE_DIR

    @property
    def prompt_path(self) -> Path:
        return BASE_DIR / self.PROMPT_DIR

    @property
    def schema_path(self) -> Path:
        return BASE_DIR / self.SCHEMA_PATH

    @property
    def audit_path(self) -> Path:
        return BASE_DIR / self.AUDIT_DIR

    @property
    def report_path(self) -> Path:
        return BASE_DIR / self.REPORT_DIR


# ==========================================
# SETTINGS INSTANCE
# ==========================================

@lru_cache
def get_settings() -> Settings:
    """
    Return a cached Settings instance.

    The configuration is loaded only once
    during the application lifecycle.
    """
    return Settings()


# Global settings instance
settings = get_settings()
