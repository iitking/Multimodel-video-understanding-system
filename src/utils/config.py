"""Configuration manager loading environment variables and YAML settings."""
from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent.parent.parent

class Settings(BaseSettings):
    app_env: str = "development"
    debug: bool = True

    # Database
    database_url: str = "sqlite+aiosqlite:///./data/mvu.db"
    sync_database_url: str = "sqlite:///./data/mvu.db"

    # Qdrant
    qdrant_url: str = "local"
    qdrant_path: str = "./data/qdrant"
    qdrant_api_key: Optional[str] = None

    # Storage
    storage_dir: str = "./data/storage"

    # API Keys
    gemini_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    frontend_port: int = 5173
    cors_origins: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "*"
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

def load_yaml_config(file_path: Path) -> Dict[str, Any]:
    if file_path.exists():
        with open(file_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {}

settings = Settings()

PIPELINE_CONFIG_PATH = ROOT_DIR / "configs" / "pipeline.yaml"
MODELS_CONFIG_PATH = ROOT_DIR / "configs" / "models.yaml"

pipeline_config: Dict[str, Any] = load_yaml_config(PIPELINE_CONFIG_PATH)
models_config: Dict[str, Any] = load_yaml_config(MODELS_CONFIG_PATH)
