"""
Core configuration settings for GIKI Nexus backend application.
Lightweight configuration supporting local file-based datasets and in-memory graph.
"""

import os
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


settings = Settings()
