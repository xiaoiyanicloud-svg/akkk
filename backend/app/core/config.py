from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BACKEND_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
GENERATED_CDN_DIR = DATA_DIR / "cdn"
BACKUPS_DIR = DATA_DIR / "backups"
GUIDES_DIR = Path(__file__).resolve().parents[1] / "data" / "guides"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AKKK Commercial API (V5.2)"
    app_secret: str = "akkk-stage1-dev-secret-change-in-prod"
    database_url: str = f"sqlite+aiosqlite:///{(DATA_DIR / 'akkk.db').as_posix()}"
    public_base_url: str = "http://localhost:5173"
    admin_base_url: str = "http://localhost:5174"
    entry_short_base_url: str = "http://localhost:5173/g"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174"

    superadmin_user: str = "superadmin"
    superadmin_pass: str = "akkk-admin-2026"

    dashscope_api_key: str = ""
    dashscope_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    dashscope_text_model: str = "qwen-plus"
    dashscope_vision_model: str = "qwen-vl-plus"

    gemini_api_key: str = ""
    gemini_text_model: str = "gemini-2.5-flash"
    gemini_vision_model: str = "gemini-2.5-flash"

    session_ttl_seconds: int = 7200
    merchant_ttl_seconds: int = 86400 * 7
    max_session_asks: int = 15
    max_session_inspects: int = 5
    min_vision_confidence: float = 0.80


settings = Settings()
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
GENERATED_CDN_DIR.mkdir(parents=True, exist_ok=True)
BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
