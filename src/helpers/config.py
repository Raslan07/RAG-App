from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str = "mini-rag"
    APP_VERSION: str = "1.0.0"
    FILE_ALLOWED_TYPES: list[str] = ["text/plain", "application/pdf"]
    FILE_MAX_SIZE_MB: int = 10
    FILE_DEFAULT_CHUNK_SIZE: int = 512000
    FILE_PROCESSING_TRIGGERED: str = "file_processing_triggered"
    MONGODB_URL: str = (
        "mongodb://admin:StrongAlphanumericPass2026@localhost:27007/?authSource=admin"
    )

    MONGODB_DATABASE: str = "mini-rag"

    GENERATION_BACKEND: str
    EMBEDDING_BACKEND: str

    OPENAI_API_KEY: str = ""
    OPENAI_API_URL: str = ""
    COHERE_API_KEY: str = ""

    GENERATION_MODEL_ID: str 
    EMBEDDING_MODEL_ID: str 
    EMBEDDING_MODEL_SIZE: int 
    INPUT_DAFAULT_MAX_CHARACTERS: int 
    GENERATION_DAFAULT_MAX_TOKENS: int 
    GENERATION_DAFAULT_TEMPERATURE: float 

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


def get_settings() -> Settings:
    return Settings()  # pyright: ignore[reportCallIssue]
