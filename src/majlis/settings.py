from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

WHISPER_MODELS = {"tiny", "base", "small", "medium", "large-v2", "large-v3"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="MAJLIS_",
        extra="ignore",
    )

    data_dir: Path = Field(default=Path("./data"))
    upload_dir: Path = Field(default=Path("./data/uploads"))
    db_path: Path = Field(default=Path("./data/majlis.db"))

    redis_url: str = "redis://localhost:6379/0"

    whisper_model: str = "base"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"

    hf_token: str | None = None
    enable_diarization: bool = True

    log_level: str = "INFO"

    @field_validator("whisper_model")
    @classmethod
    def _check_model(cls, v: str) -> str:
        if v not in WHISPER_MODELS:
            raise ValueError(f"whisper_model must be one of {sorted(WHISPER_MODELS)}")
        return v

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.upload_dir.mkdir(parents=True, exist_ok=True)


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
        _settings.ensure_dirs()
    return _settings
