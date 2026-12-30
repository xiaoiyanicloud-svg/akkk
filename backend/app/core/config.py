from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BACKEND_DIR.parent
DATA_DIR = BACKEND_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
GENERATED_CDN_DIR = DATA_DIR / "cdn"
BACKUPS_DIR = DATA_DIR / "backups"
PRIVATE_SOURCES_DIR = DATA_DIR / "private-sources"
GUIDES_DIR = Path(__file__).resolve().parents[1] / "data" / "guides"
_CANDIDATE_SEEDS = ROOT_DIR / "scripts" / "seeds"
SEEDS_DIR = _CANDIDATE_SEEDS if _CANDIDATE_SEEDS.exists() else Path("/scripts/seeds")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AKKK Commercial Closed-Loop API"
    app_secret: str = "akkk-stage1-dev-secret-change-in-prod"
    database_url: str = f"sqlite+aiosqlite:///{(DATA_DIR / 'akkk.db').as_posix()}"
    public_base_url: str = "http://localhost:5173"
    admin_base_url: str = "http://localhost:5174"
    entry_short_base_url: str = "http://localhost:5173/g"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174"

    dashscope_api_key: str = ""
    dashscope_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    dashscope_text_model: str = "qwen-plus"
    dashscope_vision_model: str = "qwen-vl-plus"
    # 提供方返回的精确版本名 -> 每百万输入和输出 token 各多少分。无报价不估价。
    extraction_prices: dict[str, tuple[int, int]] = {}

    gemini_api_key: str = ""
    gemini_text_model: str = "gemini-2.5-flash"
    gemini_vision_model: str = "gemini-2.5-flash"

    # 小灵统一 LLM 运行时配置（留空即使用本地确定性规则，填入任意一家 API Key 即自动启用）
    llm_provider: str = "auto"  # auto | dashscope | gemini | openai_compat | disabled
    llm_api_key: str = ""
    llm_base_url: str = ""
    llm_text_model: str = ""
    llm_timeout_seconds: float = 8.0
    llm_max_output_tokens: int = 380
    llm_temperature: float = 0.1
    ling_llm_enabled: bool = True
    ling_llm_max_per_minute: int = 30

    shared_rate_limits: bool = False
    load_demo_data: bool = True
    merchant_ttl_seconds: int = 86400 * 7
    max_upload_bytes: int = 2 * 1024 * 1024
    max_source_doc_bytes: int = 30 * 1024 * 1024
    max_source_image_bytes: int = 10 * 1024 * 1024
    max_source_video_bytes: int = 15 * 1024 * 1024
    # 具名运营凭据独立配置，值为既有 hash_password 的结果。缺省不开通。
    ops_accounts: dict[str, str] = {}
    ops_environment: str = "disabled"
    # 仅本地回环与独立 SQLite 可写新版指南。关闭后已签版本仍需完整校验。
    guide_release_mode: str = "disabled"

    superadmin_user: str = "admin"
    superadmin_pass: str = "akkk_super_2026"


def has_loopback_origins() -> bool:
    """仅检查三个已配置地址。具体能力仍需各自的环境与权限校验。"""
    try:
        for address in (settings.public_base_url, settings.admin_base_url, settings.entry_short_base_url):
            url = urlsplit(address)
            if (url.scheme not in ("http", "https") or url.hostname not in ("127.0.0.1", "localhost", "::1")
                    or url.username is not None or url.password is not None or url.port == 0):
                return False
    except ValueError:
        return False
    return True


settings = Settings()
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
GENERATED_CDN_DIR.mkdir(parents=True, exist_ok=True)
BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
PRIVATE_SOURCES_DIR.mkdir(parents=True, exist_ok=True)
