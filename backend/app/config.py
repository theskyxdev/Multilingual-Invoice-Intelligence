"""
Configuration settings for Invoice Intelligence API.
Uses pydantic-settings for environment variable management.
"""
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    DATABASE_URL: str = "sqlite:///database/invoice.db"
    UPLOAD_DIR: str = "uploads"
    MAX_FILE_SIZE_MB: int = 10
    
    @property
    def MAX_FILE_SIZE_BYTES(self) -> int:
        """Convert max file size from MB to bytes."""
        return self.MAX_FILE_SIZE_MB * 1024 * 1024
    
    ALLOWED_MIME_TYPES: list = ["image/jpeg", "image/png", "application/pdf"]
    
    OCR_CONFIDENCE_THRESHOLD: float = 0.75
    OCR_LANGUAGES: str = "en,hi,mr"
    
    @property
    def ocr_language_list(self) -> list:
        """Split OCR languages into a list."""
        return self.OCR_LANGUAGES.split(",")
    
    APP_VERSION: str = "0.1.0"
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


# Module-level settings instance for easy importing
settings = Settings()