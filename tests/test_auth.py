"""Tests for authentication, password hashing, RBAC, and account validation."""

from __future__ import annotations

from sqlalchemy import select

from database.connection import db_session
from database.models import User
from services.admin_service import toggle_user_active
from services.auth_service import (
    authenticate_user,
    check_role_access,
    create_admin_account,
    ensure_admin_from_env,
    register_employer,
    register_student,
    verify_password,
)


def test_student_registration_and_login_hashing():
    res = register_student(
        full_name="Ananya Rao",
        email="ananya@college.edu",
        password="Password123",
        confirm_password="Password123",
        college="NIT Test",
        course="B.Tech CS",
        academic_year="2nd Year",
        skills=["Python", "SQL"],
        interests=["Data Science"],
    )
    assert res.success is True
    assert res.role == "student"

    # Password must never be stored in plaintext
    with db_session() as session:
        user = session.scalar(select(User).where(User.email == "ananya@college.edu"))
        assert user is not None
        assert user.password_hash != "Password123"
        assert verify_password("Password123", user.password_hash)

    login = authenticate_user("ananya@college.edu", "Password123", expected_role="student")
    assert login.success is True
    assert login.user_id == res.user_id


def test_duplicate_email_and_invalid_login_blocked():
    register_student(
        full_name="Student One",
        email="dup@college.edu",
        password="Password123",
        confirm_password="Password123",
        college="ABC College",
        course="BCA",
        academic_year="1st Year",
        skills=["Python"],
        interests=[],
    )
    dup = register_student(
        full_name="Student Two",
        email="dup@college.edu",
        password="Password123",
        confirm_password="Password123",
        college="ABC College",
        course="BCA",
        academic_year="1st Year",
        skills=[],
        interests=[],
    )
    assert dup.success is False
    assert "already exists" in dup.message.lower()

    bad_pw = authenticate_user("dup@college.edu", "WrongPassword1", expected_role="student")
    assert bad_pw.success is False

    wrong_role = authenticate_user("dup@college.edu", "Password123", expected_role="employer")
    assert wrong_role.success is False


def test_password_mismatch_and_weak_password():
    mismatch = register_student(
        full_name="Test",
        email="t1@college.edu",
        password="Password123",
        confirm_password="Password999",
        college="ABC",
        course="BSc",
        academic_year="1st Year",
        skills=[],
        interests=[],
    )
    assert mismatch.success is False

    weak = register_student(
        full_name="Test",
        email="t2@college.edu",
        password="short",
        confirm_password="short",
        college="ABC",
        course="BSc",
        academic_year="1st Year",
        skills=[],
        interests=[],
    )
    assert weak.success is False


def test_employer_registration_and_env_admin_rbac(monkeypatch):
    emp = register_employer(
        employer_name="Kiran Desai",
        organisation_name="BrightPath Labs",
        email="kiran@brightpath.com",
        password="Password123",
        confirm_password="Password123",
        organisation_description="EdTech startup offering micro-projects.",
        organisation_type="Startup",
    )
    assert emp.success is True
    assert emp.role == "employer"

    monkeypatch.setenv("MICROCAREER_ADMIN_EMAIL", "admin@microcareer.local")
    monkeypatch.setenv("MICROCAREER_ADMIN_PASSWORD", "AdminSecure99!")
    admin_id = ensure_admin_from_env()
    assert admin_id is not None

    adm_login = authenticate_user("admin@microcareer.local", "AdminSecure99!", expected_role="admin")
    assert adm_login.success is True
    assert check_role_access("admin", {"admin"}) is True
    assert check_role_access("student", {"admin"}) is False
    assert check_role_access("employer", {"student"}) is False

    # Deactivate employer and verify login fails
    ok, _ = toggle_user_active(admin_id, emp.user_id, False)
    assert ok is True
    blocked = authenticate_user("kiran@brightpath.com", "Password123", expected_role="employer")
    assert blocked.success is False

    # Controlled CLI helper creates second admin properly
    adm2 = create_admin_account("secadmin@microcareer.local", "AdminPass123!")
    assert adm2.success is True
