"""
Database configuration and session management for GIKI Nexus Teammate Finder.
Uses SQLite via SQLAlchemy 2.0 with connection pooling and dependency injection.
"""

from typing import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from backend.app.core.config import settings

# SQLite connection args
connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency for yielding database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(engine_instance=None) -> None:
    """Initialize database tables and apply lightweight additive migrations for existing SQLite DBs."""
    target_engine = engine_instance or engine
    Base.metadata.create_all(bind=target_engine)

    # Ensure pre-existing SQLite databases receive new Project columns cleanly
    if target_engine.dialect.name == "sqlite":
        with target_engine.begin() as conn:
            cols = {
                row[1]
                for row in conn.execute(text("PRAGMA table_info(projects)")).fetchall()
            }
            if cols:
                if "project_type" not in cols:
                    conn.execute(
                        text("ALTER TABLE projects ADD COLUMN project_type VARCHAR(20) NOT NULL DEFAULT 'GENERAL'")
                    )
                if "details" not in cols:
                    conn.execute(
                        text("ALTER TABLE projects ADD COLUMN details TEXT NOT NULL DEFAULT '{}'")
                    )
            rep_cols = {
                row[1]
                for row in conn.execute(text("PRAGMA table_info(project_feed_replies)")).fetchall()
            }
            if rep_cols and "likes_count" not in rep_cols:
                conn.execute(
                    text("ALTER TABLE project_feed_replies ADD COLUMN likes_count INTEGER NOT NULL DEFAULT 0")
                )
            prof_cols = {
                row[1]
                for row in conn.execute(text("PRAGMA table_info(student_profiles)")).fetchall()
            }
            if prof_cols and "contributor_role" not in prof_cols:
                conn.execute(
                    text("ALTER TABLE student_profiles ADD COLUMN contributor_role VARCHAR(40) NOT NULL DEFAULT 'UNDERGRAD'")
                )
            if prof_cols and "phone_number" not in prof_cols:
                conn.execute(
                    text("ALTER TABLE student_profiles ADD COLUMN phone_number VARCHAR(30)")
                )
            int_cols = {
                row[1]
                for row in conn.execute(text("PRAGMA table_info(project_interests)")).fetchall()
            }
            if int_cols:
                if "contact_email" not in int_cols:
                    conn.execute(
                        text("ALTER TABLE project_interests ADD COLUMN contact_email VARCHAR(150)")
                    )
                if "contact_phone" not in int_cols:
                    conn.execute(
                        text("ALTER TABLE project_interests ADD COLUMN contact_phone VARCHAR(30)")
                    )
