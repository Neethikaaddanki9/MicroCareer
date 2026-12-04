"""Authentication, registration, password hashing, and RBAC services."""

from __future__ import annotations

import os
import re
import secrets
from dataclasses import dataclass
import hashlib
import hmac
from typing import Iterable, List, Optional, Tuple

try:
    import bcrypt  # type: ignore

    _HAS_BCRYPT = True
except Exception:
    bcrypt = None
    _HAS_BCRYPT = False

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.connection import db_session
from database.models import EmployerProfile, Skill, StudentProfile, StudentSkill, User

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


@dataclass
class AuthResult:
    success: bool
    message: str
    user_id: Optional[int] = None
    role: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[str] = None


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt when available, else salted scrypt KDF."""
    if _HAS_BCRYPT and bcrypt is not None:
        salt = bcrypt.gensalt(rounds=12)
        hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
        return hashed.decode("utf-8")

    salt_bytes = secrets.token_bytes(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt_bytes,
        n=16384,
        r=8,
        p=1,
        dklen=32,
    )
    return f"scrypt$16384$8$1${salt_bytes.hex()}${derived.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt or scrypt hash."""
    if not password or not password_hash:
        return False
    try:
        if password_hash.startswith("scrypt$"):
            parts = password_hash.split("$")
            if len(parts) != 6:
                return False
            _, n_str, r_str, p_str, salt_hex, hash_hex = parts
            derived = hashlib.scrypt(
                password.encode("utf-8"),
                salt=bytes.fromhex(salt_hex),
                n=int(n_str),
                r=int(r_str),
                p=int(p_str),
                dklen=32,
            )
            return hmac.compare_digest(derived.hex(), hash_hex)
        if _HAS_BCRYPT and bcrypt is not None:
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        return False
    except Exception:
        return False


def validate_email(email: str) -> bool:
    return bool(email and EMAIL_RE.match(email.strip()))


def validate_password_strength(password: str) -> Tuple[bool, str]:
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not any(ch.isalpha() for ch in password) or not any(ch.isdigit() for ch in password):
        return False, "Password must contain at least one letter and one number."
    return True, ""


def _generate_portfolio_slug(session: Session, full_name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", full_name.lower()).strip("-") or "student"
    base = base[:40]
    for _ in range(10):
        candidate = f"{base}-{secrets.token_hex(3)}"
        exists = session.scalar(
            select(StudentProfile.id).where(StudentProfile.portfolio_slug == candidate)
        )
        if not exists:
            return candidate
    return f"{base}-{secrets.token_hex(6)}"


def get_or_create_skill(session: Session, skill_name: str, category: str = "General", is_custom: bool = True) -> Skill:
    cleaned = skill_name.strip()
    existing = session.scalar(select(Skill).where(Skill.name.ilike(cleaned)))
    if existing:
        return existing
    skill = Skill(name=cleaned, category=category, is_custom=is_custom)
    session.add(skill)
    session.flush()
    return skill


def register_student(
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
    college: str,
    course: str,
    academic_year: str,
    skills: List[str],
    interests: List[str],
) -> AuthResult:
    """Register a new student account and create their profile and initial self-reported skills."""
    full_name = full_name.strip()
    email = email.strip().lower()
    college = college.strip()
    course = course.strip()
    academic_year = academic_year.strip()

    if not full_name:
        return AuthResult(False, "Full name is required.")
    if not validate_email(email):
        return AuthResult(False, "Please enter a valid email address.")
    if password != confirm_password:
        return AuthResult(False, "Passwords do not match.")
    ok_pw, pw_msg = validate_password_strength(password)
    if not ok_pw:
        return AuthResult(False, pw_msg)
    if not college or not course or not academic_year:
        return AuthResult(False, "College, course/degree, and academic year are required.")

    with db_session() as session:
        existing = session.scalar(select(User).where(User.email == email))
        if existing:
            return AuthResult(False, "An account with this email address already exists.")

        user = User(
            email=email,
            password_hash=hash_password(password),
            role="student",
            full_name=full_name,
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        session.flush()

        slug = _generate_portfolio_slug(session, full_name)
        profile = StudentProfile(
            user_id=user.id,
            college=college,
            course=course,
            academic_year=academic_year,
            interests=", ".join([i.strip() for i in interests if i.strip()]),
            preferred_categories="",
            weekly_availability_hours=8,
            portfolio_public=True,
            portfolio_slug=slug,
        )
        session.add(profile)
        session.flush()

        seen_skills = set()
        for s_name in skills:
            cleaned = s_name.strip()
            if not cleaned or cleaned.lower() in seen_skills:
                continue
            seen_skills.add(cleaned.lower())
            skill_obj = get_or_create_skill(session, cleaned, category="General", is_custom=True)
            session.add(
                StudentSkill(
                    student_id=profile.id,
                    skill_id=skill_obj.id,
                    proficiency="Beginner",
                    source_type="self_reported",
                    verified_project_count=0,
                )
            )

        session.flush()
        return AuthResult(
            True,
            "Student account created successfully.",
            user_id=user.id,
            role=user.role,
            full_name=user.full_name,
            email=user.email,
        )


def register_employer(
    employer_name: str,
    organisation_name: str,
    email: str,
    password: str,
    confirm_password: str,
    organisation_description: str,
    organisation_type: str,
    require_admin_approval: Optional[bool] = None,
) -> AuthResult:
    """Register a new employer/mentor account."""
    employer_name = employer_name.strip()
    organisation_name = organisation_name.strip()
    email = email.strip().lower()
    organisation_description = organisation_description.strip()
    organisation_type = organisation_type.strip()

    if not employer_name or not organisation_name:
        return AuthResult(False, "Employer name and organisation name are required.")
    if not validate_email(email):
        return AuthResult(False, "Please enter a valid official email address.")
    if password != confirm_password:
        return AuthResult(False, "Passwords do not match.")
    ok_pw, pw_msg = validate_password_strength(password)
    if not ok_pw:
        return AuthResult(False, pw_msg)
    if not organisation_type or not organisation_description:
        return AuthResult(False, "Organisation type and description are required.")

    if require_admin_approval is None:
        require_admin_approval = os.getenv("REQUIRE_EMPLOYER_APPROVAL", "true").lower() == "true"

    approval_status = "pending" if require_admin_approval else "approved"

    with db_session() as session:
        existing = session.scalar(select(User).where(User.email == email))
        if existing:
            return AuthResult(False, "An account with this email address already exists.")

        user = User(
            email=email,
            password_hash=hash_password(password),
            role="employer",
            full_name=employer_name,
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        session.flush()

        emp = EmployerProfile(
            user_id=user.id,
            organisation_name=organisation_name,
            organisation_type=organisation_type,
            organisation_description=organisation_description,
            approval_status=approval_status,
            is_demo=False,
        )
        session.add(emp)
        session.flush()

        msg = (
            "Employer account registered. Your account is pending admin approval before projects can be published."
            if approval_status == "pending"
            else "Employer account registered and approved."
        )
        return AuthResult(
            True,
            msg,
            user_id=user.id,
            role=user.role,
            full_name=user.full_name,
            email=user.email,
        )


def authenticate_user(email: str, password: str, expected_role: Optional[str] = None) -> AuthResult:
    """Authenticate a user by email and password, optionally enforcing a role."""
    email_clean = (email or "").strip().lower()
    if not email_clean or not password:
        return AuthResult(False, "Email and password are required.")

    with db_session() as session:
        user = session.scalar(select(User).where(User.email == email_clean))
        if not user or not verify_password(password, user.password_hash):
            return AuthResult(False, "Invalid email or password.")
        if not user.is_active:
            return AuthResult(False, "This account has been deactivated. Contact the platform administrator.")
        if expected_role and user.role != expected_role:
            return AuthResult(
                False,
                f"This account is registered as '{user.role}'. Please use the {user.role.title()} login tab.",
            )

        return AuthResult(
            True,
            "Login successful.",
            user_id=user.id,
            role=user.role,
            full_name=user.full_name,
            email=user.email,
        )


def ensure_admin_from_env() -> Optional[int]:
    """Create or verify an admin account solely from environment variables or Streamlit secrets."""
    admin_email = os.getenv("MICROCAREER_ADMIN_EMAIL", "").strip().lower()
    admin_password = os.getenv("MICROCAREER_ADMIN_PASSWORD", "").strip()
    admin_name = os.getenv("MICROCAREER_ADMIN_NAME", "Platform Administrator").strip()

    if not admin_email or not admin_password:
        try:
            import streamlit as st

            admin_email = admin_email or str(st.secrets.get("MICROCAREER_ADMIN_EMAIL", "")).strip().lower()
            admin_password = admin_password or str(st.secrets.get("MICROCAREER_ADMIN_PASSWORD", "")).strip()
            admin_name = str(st.secrets.get("MICROCAREER_ADMIN_NAME", admin_name)).strip()
        except Exception:
            pass

    if not admin_email or not admin_password:
        return None

    with db_session() as session:
        existing = session.scalar(select(User).where(User.email == admin_email))
        if existing:
            if existing.role != "admin":
                return None
            return existing.id

        admin_user = User(
            email=admin_email,
            password_hash=hash_password(admin_password),
            role="admin",
            full_name=admin_name or "Platform Administrator",
            is_active=True,
            is_verified=True,
        )
        session.add(admin_user)
        session.flush()
        return admin_user.id


def create_admin_account(email: str, password: str, full_name: str = "Platform Administrator") -> AuthResult:
    """Controlled CLI helper to provision an administrator account."""
    email = email.strip().lower()
    if not validate_email(email):
        return AuthResult(False, "Invalid admin email address.")
    ok_pw, msg = validate_password_strength(password)
    if not ok_pw:
        return AuthResult(False, msg)

    with db_session() as session:
        existing = session.scalar(select(User).where(User.email == email))
        if existing:
            return AuthResult(False, "An account with this email already exists.")
        user = User(
            email=email,
            password_hash=hash_password(password),
            role="admin",
            full_name=full_name.strip() or "Platform Administrator",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        session.flush()
        return AuthResult(
            True,
            "Admin account created successfully.",
            user_id=user.id,
            role="admin",
            full_name=user.full_name,
            email=user.email,
        )


def check_role_access(user_role: Optional[str], allowed_roles: Iterable[str]) -> bool:
    """Return True if the active session role is allowed to access a protected route."""
    if not user_role:
        return False
    return user_role in set(allowed_roles)
