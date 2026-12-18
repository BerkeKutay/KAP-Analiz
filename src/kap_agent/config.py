"""Application settings, loaded once from environment variables / .env."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _as_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_rpm: int = 10
    gemini_max_retries: int = 5
    llm_cache_dir: Path = Path(".cache/llm")
    llm_cache_enabled: bool = True
    db_path: Path = Path("data/processed/kap.db")
    index_dir: Path = Path("data/processed/chroma")


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Build Settings from `env`, or from .env + os.environ when `env` is None.

    Passing an explicit mapping keeps tests hermetic (no real .env involved).
    """
    if env is None:
        load_dotenv()
        env = os.environ

    defaults = Settings()
    return Settings(
        gemini_api_key=env.get("GEMINI_API_KEY", defaults.gemini_api_key),
        gemini_model=env.get("GEMINI_MODEL") or defaults.gemini_model,
        gemini_rpm=int(env.get("GEMINI_RPM") or defaults.gemini_rpm),
        gemini_max_retries=int(env.get("GEMINI_MAX_RETRIES") or defaults.gemini_max_retries),
        llm_cache_dir=Path(env.get("LLM_CACHE_DIR") or defaults.llm_cache_dir),
        db_path=Path(env.get("KAP_DB_PATH") or defaults.db_path),
        index_dir=Path(env.get("KAP_INDEX_DIR") or defaults.index_dir),
        llm_cache_enabled=_as_bool(env.get("LLM_CACHE_ENABLED", str(defaults.llm_cache_enabled))),
    )
