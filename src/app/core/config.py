"""Application configuration and settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Resume Screener API"
    app_version: str = "1.0.0"
    debug: bool = False
    environment: Literal["development", "staging", "production"] = "development"

    # OpenAI Configuration
    openai_api_key: str = Field(..., description="OpenAI API key")
    openai_model: str = Field(
        default="gpt-5-nano",
        description="OpenAI model to use for resume screening",
    )
    openai_max_tokens: int = Field(
        default=16384,
        description="Maximum tokens for OpenAI response",
    )

    # File Upload Configuration
    max_file_size_mb: int = Field(
        default=10,
        description="Maximum file size in MB",
    )
    allowed_extensions: set[str] = Field(
        default={
            ".pdf",
            ".docx",
            ".doc",
            ".txt",
            ".rtf",
            ".xlsx",
            ".xls",
            ".pptx",
            ".ppt",
            ".md",
        },
        description="Allowed file extensions for upload",
    )


@lru_cache
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()
