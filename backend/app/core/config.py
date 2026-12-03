"""
Core configuration settings for GIKI Nexus backend application.
Lightweight configuration supporting local file-based datasets and in-memory graph.
"""

import os
import secrets
from pathlib import Path
from typing import List
from dotenv import load_dotenv

# Determine project root dynamically from this file location:
# backend/app/core/config.py -> backend/app/core -> backend/app -> backend -> project_root
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
load_dotenv(PROJECT_ROOT / ".env")

REQUIRED_DATASET_FILES = (
    "units.json",
    "faculty.json",
    "courses.json",
    "publications.json",
    "research_areas.json",
    "programs.json",
    "other_personnel.json",
    "coursehub_instructor_links.json",
)


def _env_bool(name: str, default: bool) -> bool:
    """Read a true/false environment variable (1/true/yes/on are true)."""
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def has_required_datasets(directory: Path) -> bool:
    """Return True if directory contains every required academic dataset JSON file."""
    return directory.exists() and all((directory / name).is_file() for name in REQUIRED_DATASET_FILES)


class Settings:
    PROJECT_NAME: str = "GIKI Nexus"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    
    # Path configuration
    BASE_DIR: Path = PROJECT_ROOT
    DATA_DIR: Path = PROJECT_ROOT / "data"
    PROCESSED_DATA_DIR: Path = PROJECT_ROOT / "data" / "processed"
    RAW_DATA_DIR: Path = PROJECT_ROOT / "data" / "raw"
    SAMPLE_DATA_DIR: Path = PROJECT_ROOT / "data" / "sample"
    SEED_DATASET_DIR: Path = PROJECT_ROOT / "GIKI_Nexus_dataset" / "out"

    @classmethod
    def resolve_source_data_dir(cls) -> Path:
        """
        Return the active read-only source dataset directory.
        Prefers data/raw when populated; falls back to the repository-tracked
        GIKI_Nexus_dataset/out directory on fresh clones.
        """
        if has_required_datasets(cls.RAW_DATA_DIR):
            return cls.RAW_DATA_DIR
        if has_required_datasets(cls.SEED_DATASET_DIR):
            return cls.SEED_DATASET_DIR
        return cls.RAW_DATA_DIR
    
    # CORS configuration
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]
    
    # Database configuration (SQLite for Teammate Finder)
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(PROJECT_ROOT / 'data' / 'teammates.db').as_posix()}"
    )

    # Graph Engine Selection (defaults to networkx for zero-dep local execution)
    GRAPH_BACKEND: str = os.getenv("GRAPH_BACKEND", "networkx")

    # AI Academic Assistant (Milestone 3) LLM Configuration
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "gemini").lower()
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-flash-lite-latest")
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_ORCHESTRATOR_MODEL: str = os.getenv("GROQ_ORCHESTRATOR_MODEL", "openai/gpt-oss-20b")
    GROQ_SYNTHESIS_MODEL: str = os.getenv("GROQ_SYNTHESIS_MODEL", "openai/gpt-oss-120b")
    COURSEHUB_BASE_URL: str = os.getenv("COURSEHUB_BASE_URL", "https://www.gikicoursehub.app")

    # Rate limiting (per client IP, per minute)
    RATE_LIMIT_ENABLED: bool = _env_bool("RATE_LIMIT_ENABLED", True)
    RATE_LIMIT_ASSISTANT_PER_MIN: int = int(os.getenv("RATE_LIMIT_ASSISTANT_PER_MIN", "15"))
    RATE_LIMIT_WRITE_PER_MIN: int = int(os.getenv("RATE_LIMIT_WRITE_PER_MIN", "40"))
    RATE_LIMIT_AUTH_PER_MIN: int = int(os.getenv("RATE_LIMIT_AUTH_PER_MIN", "10"))

    # Demo data: seed sample teammate profiles/projects into an empty database
    SEED_DEMO_DATA: bool = _env_bool("SEED_DEMO_DATA", True)

    # Account sign-in (Email/Password + optional Google OAuth)
    GOOGLE_CLIENT_ID: str = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    ALLOWED_EMAIL_DOMAIN: str = os.getenv("ALLOWED_EMAIL_DOMAIN", "").strip().lower()
    # Optional SMTP settings for password-reset emails (dev fallback returns code when unset)
    SMTP_HOST: str = os.getenv("SMTP_HOST", "").strip()
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "").strip()
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "").strip()
    SMTP_FROM: str = os.getenv("SMTP_FROM", "").strip()
    # Signs session tokens. A random per-process value is used when unset,
    # which logs everyone out on restart; set a fixed value in production.
    SESSION_SECRET: str = os.getenv("SESSION_SECRET", "") or secrets.token_hex(32)
    SESSION_TTL_HOURS: int = int(os.getenv("SESSION_TTL_HOURS", "168"))
    # When sign-in is enabled, also require it to create a profile
    REQUIRE_SIGN_IN: bool = _env_bool("REQUIRE_SIGN_IN", False)

    @property
    def auth_enabled(self) -> bool:
        return bool(self.GOOGLE_CLIENT_ID)


settings = Settings()
