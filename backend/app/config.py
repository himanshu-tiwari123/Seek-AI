from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App config loaded from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "SeekAI"
    debug: bool = True

    database_url: str = "sqlite:///./seekai.db"

    upload_dir: str = "./uploads"
    max_upload_mb: int = 100
    max_duration_seconds: int = 900

    qdrant_url: str = "http://127.0.0.1:6333"
    qdrant_api_key: str | None = None
    qdrant_collection: str = "seekai_chunks"

    whisper_model: str = "base"
    whisper_compute_type: str = "int8"
    whisper_min_avg_logprob: float = -1.0
    whisper_max_no_speech_prob: float = 0.6

    embedding_model: str = "BAAI/bge-small-en-v1.5"

    # Overlapping transcript windows (seconds)
    chunk_window_seconds: float = 30.0
    chunk_overlap_seconds: float = 10.0

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
