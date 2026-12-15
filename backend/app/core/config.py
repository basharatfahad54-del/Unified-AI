from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Unified AI Humanizer"
    app_version: str = "1.0.0"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"

    # CORS. Comma-separated origins; regex allows Vercel preview deployments.
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "https://frontend-1tyd.vercel.app"
    )
    cors_allow_origin_regex: str = r"https://.*\.vercel\.app"

    # SQLite history. On Vercel, leave empty to use a writable /tmp fallback.
    history_db_path: str = ""

    # LLM (OpenAI-compatible) settings
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: int = 60

    # Local transformer model (optional)
    local_model_name: str = ""
    local_model_device: str = "cpu"
    local_model_max_length: int = 512

    # Processing
    default_intensity: int = Field(default=70, ge=10, le=100)
    max_input_chars: int = Field(default=50000, ge=100, le=500000)
    chunk_size_chars: int = Field(default=2800, ge=200, le=20000)
    chunk_overlap_chars: int = Field(default=200, ge=0, le=2000)

    # Training
    training_base_model: str = "t5-small"
    training_output_dir: str = "./app/training/artifacts"
    training_dataset_path: str = "./datasets/processed/train.jsonl"
    training_eval_dataset_path: str = "./datasets/processed/eval.jsonl"

    # Modes
    default_mode: Literal["rule", "llm", "hybrid", "local_model"] = "hybrid"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
