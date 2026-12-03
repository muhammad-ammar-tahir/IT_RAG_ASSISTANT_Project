"""Application configuration loaded from environment variables (.env)."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

REQUIRED_ENV_VARS = (
    "AZURE_OPENAI_API_KEY",
    "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_API_VERSION",
    "AZURE_OPENAI_CHAT_DEPLOYMENT",
    "AZURE_OPENAI_EMBEDDING_DEPLOYMENT",
)


def _require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise EnvironmentError(
            f"Missing required environment variable '{name}'. "
            "Copy .env.example to .env and populate all Azure OpenAI settings."
        )
    return value


def validate_required_env() -> None:
    """Validate that all mandatory Azure OpenAI environment variables are set."""
    missing = [name for name in REQUIRED_ENV_VARS if not os.getenv(name, "").strip()]
    if missing:
        raise EnvironmentError(
            "Missing required Azure OpenAI environment variable(s): "
            f"{', '.join(missing)}. "
            "Copy .env.example to .env and configure your Azure OpenAI credentials."
        )


validate_required_env()

AZURE_OPENAI_API_KEY: str = _require_env("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_ENDPOINT: str = _require_env("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_API_VERSION: str = _require_env("AZURE_OPENAI_API_VERSION")
AZURE_OPENAI_CHAT_DEPLOYMENT: str = _require_env("AZURE_OPENAI_CHAT_DEPLOYMENT")
AZURE_OPENAI_EMBEDDING_DEPLOYMENT: str = _require_env("AZURE_OPENAI_EMBEDDING_DEPLOYMENT")

DATA_DIR: Path = PROJECT_ROOT / "data"
RAW_DATA_DIR: Path = DATA_DIR / "raw"
METADATA_CSV_PATH: Path = DATA_DIR / "metadata.csv"

CHROMA_DIR: str = os.getenv("CHROMA_DIR", str(PROJECT_ROOT / "chroma_db"))
COLLECTION_NAME: str = os.getenv("COLLECTION_NAME", "it_kb_chunks")
DEFAULT_TOP_K: int = int(os.getenv("DEFAULT_TOP_K", "5"))
MIN_RELEVANCE_SCORE: float = float(os.getenv("MIN_RELEVANCE_SCORE", "0.25"))
RRF_K: int = int(os.getenv("RRF_K", "60"))
