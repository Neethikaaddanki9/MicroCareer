"""Pytest fixtures providing isolated temporary SQLite databases per test."""

from __future__ import annotations

import pytest

from database.connection import reset_engine
from database.initialize import init_db


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Give each test a fresh isolated SQLite database and clean env settings."""
    db_file = tmp_path / "test_microcareer.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("REQUIRE_EMPLOYER_APPROVAL", "true")
    monkeypatch.setenv("REQUIRE_PROJECT_APPROVAL", "true")
    monkeypatch.setenv("AUTO_SEED_DEMO", "false")
    monkeypatch.delenv("MICROCAREER_ADMIN_EMAIL", raising=False)
    monkeypatch.delenv("MICROCAREER_ADMIN_PASSWORD", raising=False)

    import services.student_service as student_service
    import services.submission_service as submission_service

    monkeypatch.setattr(student_service, "UPLOAD_ROOT", tmp_path / "avatars")
    monkeypatch.setattr(submission_service, "UPLOAD_DIR", tmp_path / "submissions")

    engine = reset_engine(f"sqlite:///{db_file.as_posix()}")
    init_db(seed_demo_if_empty=False)
    yield engine
    engine.dispose()
