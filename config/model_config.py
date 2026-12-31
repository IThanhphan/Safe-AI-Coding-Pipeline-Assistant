from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from config.settings import BASE_DIR


class GeminiConfig(BaseSettings):
    """
    Configuration for Google Gemini.
    """

    # API configuration
    api_key: SecretStr = SecretStr("")
    model_name: str = "gemini-3.5-flash-lite"

    # Generation configuration
    temperature: float = Field(
        default=0.2,
        ge=0.0,
        le=2.0
    )

    max_tokens: int = Field(
        default=8192,
        gt=0
    )

    timeout: int = Field(
        default=120,
        gt=0
    )

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        env_prefix="GEMINI_",
        extra="ignore",
    )

    @property
    def provider(self) -> str:
        return "gemini"

    def validate_api_key(self) -> None:
        """
        Ensure API key is configured before making requests.
        """
        if not self.api_key.get_secret_value().strip():
            raise ValueError("GEMINI_API_KEY is not configured.")


class GroqConfig(BaseSettings):
    """
    Configuration for Groq.
    """

    # API configuration
    api_key: SecretStr = SecretStr("")
    model_name: str = "openai/gpt-oss-120b"

    # Generation configuration
    temperature: float = Field(
        default=0.2,
        ge=0.0,
        le=2.0
    )

    max_tokens: int = Field(
        default=8192,
        gt=0
    )

    timeout: int = Field(
        default=120,
        gt=0
    )

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        env_prefix="GROQ_",
        extra="ignore",
    )

    @property
    def provider(self) -> str:
        return "groq"

    def validate_api_key(self) -> None:
        """
        Ensure API key is configured before making requests.
        """
        if not self.api_key.get_secret_value().strip():
            raise ValueError("GROQ_API_KEY is not configured.")


# ==========================================
# MODEL CONFIGURATION FACTORY
# ==========================================

@lru_cache
def get_gemini_config() -> GeminiConfig:
    """
    Return cached Gemini configuration.
    """
    return GeminiConfig()


@lru_cache
def get_groq_config() -> GroqConfig:
    """
    Return cached Groq configuration.
    """
    return GroqConfig()


# ==========================================
# GLOBAL MODEL CONFIGURATIONS
# ==========================================

gemini_config = get_gemini_config()
groq_config = get_groq_config()
