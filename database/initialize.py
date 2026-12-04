"""Database initialization, core skill catalog seeding, and lightweight schema migration."""

from __future__ import annotations

import os
from typing import Dict, List, Tuple

from sqlalchemy import inspect, select, text

from database.connection import Base, db_session, get_engine
from database.models import Skill

CORE_SKILLS: List[Tuple[str, str]] = [
    ("Python", "Programming & Data"),
    ("Java", "Programming & Data"),
    ("C/C++", "Programming & Data"),
    ("Data Analysis", "Data Science"),
    ("Pandas", "Data Science"),
    ("Data Visualisation", "Data Science"),
    ("Excel", "Analytics & Business"),
    ("SQL", "Programming & Data"),
    ("Machine Learning", "Artificial Intelligence"),
    ("Web Development", "Software Engineering"),
    ("HTML/CSS", "Software Engineering"),
    ("JavaScript", "Software Engineering"),
    ("Graphic Design", "Design & Creative"),
    ("UI/UX", "Design & Creative"),
    ("Content Writing", "Marketing & Media"),
    ("Digital Marketing", "Marketing & Media"),
    ("Streamlit", "Software Engineering"),
    ("Matplotlib", "Data Science"),
    ("Figma", "Design & Creative"),
    ("Git/GitHub", "Software Engineering"),
]

PROJECT_CATEGORIES: List[str] = [
    "Data Science & Analytics",
    "Software & Web Development",
    "Artificial Intelligence & ML",
    "UI/UX & Graphic Design",
    "Business & Excel Operations",
    "Content & Digital Marketing",
]


def _run_safe_migrations(engine) -> None:
    """Add any newly introduced columns on existing databases without destructive changes."""
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    migrations: Dict[str, List[Tuple[str, str]]] = {
        "projects": [
            ("is_reported", "BOOLEAN NOT NULL DEFAULT 0"),
            ("report_reason", "TEXT NOT NULL DEFAULT ''"),
            ("provider_label", "VARCHAR(200) NOT NULL DEFAULT 'MicroCareer AI Practice Studio'"),
        ],
        "student_profiles": [
            ("portfolio_public", "BOOLEAN NOT NULL DEFAULT 1"),
        ],
    }

    with engine.begin() as conn:
        for table, columns in migrations.items():
            if table not in existing_tables:
                continue
            existing_cols = {col["name"] for col in inspector.get_columns(table)}
            for col_name, col_def in columns:
                if col_name not in existing_cols:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}"))


def seed_core_skills() -> None:
    """Ensure all standard MicroCareer skill categories exist in the skills table."""
    with db_session() as session:
        for name, category in CORE_SKILLS:
            exists = session.scalar(select(Skill).where(Skill.name == name))
            if not exists:
                session.add(Skill(name=name, category=category, is_custom=False))


def init_db(seed_demo_if_empty: bool = False) -> None:
    """Create database tables, apply lightweight migrations, and seed core skills & env admin."""
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    _run_safe_migrations(engine)
    seed_core_skills()

    from services.auth_service import ensure_admin_from_env

    ensure_admin_from_env()

    auto_seed = seed_demo_if_empty or os.getenv("AUTO_SEED_DEMO", "false").lower() == "true"
    if auto_seed:
        from database.seed_data import seed_demo_data

        seed_demo_data(only_if_empty=True)


if __name__ == "__main__":
    init_db(seed_demo_if_empty=False)
    print("MicroCareer database initialized successfully.")
