"""Shared paths and environment settings loaded from .env."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
VIDEOS_CSV = ROOT / "videos.csv"

# 콘텐츠 유형 (발표자료 기준)
CONTENT_TYPES = {
    "A": "개인·예능형",
    "B": "음악",
    "C": "외부·광고",
}

load_dotenv(ROOT / ".env")


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name}이(가) .env에 설정되어 있지 않습니다. .env.example을 참고하세요.")
    return value


def youtube_api_key() -> str:
    return require_env("YOUTUBE_API_KEY")


def llm_settings() -> dict[str, str]:
    return {
        "base_url": require_env("LLM_BASE_URL"),
        "api_key": require_env("LLM_API_KEY"),
        "model": require_env("LLM_MODEL"),
    }
