"""Student profile, skills management, and safe profile photo upload services."""

from __future__ import annotations

import os
import re
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from database.connection import BASE_DIR, db_session
from database.models import Skill, StudentProfile, StudentSkill, User
from services.auth_service import get_or_create_skill

UPLOAD_ROOT = BASE_DIR / "uploads" / "avatars"
ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
URL_RE = re.compile(r"^https?://[^\s]+$", re.IGNORECASE)


def _csv_to_list(raw: str) -> List[str]:
    return [item.strip() for item in (raw or "").split(",") if item.strip()]


def _list_to_csv(items: List[str]) -> str:
    seen = set()
    cleaned: List[str] = []
    for item in items:
        val = item.strip()
        if val and val.lower() not in seen:
            seen.add(val.lower())
            cleaned.append(val)
    return ", ".join(cleaned)


def get_all_catalog_skills() -> List[Dict]:
    """Return all skills in the global skills table."""
    with db_session() as session:
        skills = session.scalars(select(Skill).order_by(Skill.name.asc())).all()
        return [{"id": s.id, "name": s.name, "category": s.category, "is_custom": s.is_custom} for s in skills]


def get_student_profile_by_user(user_id: int) -> Optional[Dict]:
    """Load complete student profile, user info, and skills."""
    with db_session() as session:
        profile = session.scalar(
            select(StudentProfile)
            .options(
                selectinload(StudentProfile.user),
                selectinload(StudentProfile.skills).selectinload(StudentSkill.skill),
            )
            .where(StudentProfile.user_id == user_id)
        )
        if not profile:
            return None
        return _serialize_student_profile(profile)


def get_student_profile_by_id(student_id: int) -> Optional[Dict]:
    """Load complete student profile by student_profiles.id."""
    with db_session() as session:
        profile = session.scalar(
            select(StudentProfile)
            .options(
                selectinload(StudentProfile.user),
                selectinload(StudentProfile.skills).selectinload(StudentSkill.skill),
            )
            .where(StudentProfile.id == student_id)
        )
        if not profile:
            return None
        return _serialize_student_profile(profile)


def _serialize_student_profile(profile: StudentProfile) -> Dict:
    skills_list = []
    for ss in profile.skills:
        skills_list.append(
            {
                "student_skill_id": ss.id,
                "skill_id": ss.skill_id,
                "name": ss.skill.name,
                "category": ss.skill.category,
                "proficiency": ss.proficiency,
                "source_type": ss.source_type,  # 'self_reported' or 'assessed'
                "verified_project_count": ss.verified_project_count,
            }
        )
    skills_list.sort(key=lambda x: (0 if x["source_type"] == "assessed" else 1, x["name"]))

    return {
        "student_id": profile.id,
        "user_id": profile.user_id,
        "full_name": profile.user.full_name,
        "email": profile.user.email,
        "college": profile.college,
        "course": profile.course,
        "academic_year": profile.academic_year,
        "about_me": profile.about_me,
        "interests": _csv_to_list(profile.interests),
        "preferred_categories": _csv_to_list(profile.preferred_categories),
        "weekly_availability_hours": profile.weekly_availability_hours,
        "github_url": profile.github_url,
        "portfolio_url": profile.portfolio_url,
        "profile_photo_path": profile.profile_photo_path,
        "portfolio_public": profile.portfolio_public,
        "portfolio_slug": profile.portfolio_slug,
        "skills": skills_list,
    }


def update_student_profile(
    user_id: int,
    full_name: str,
    college: str,
    course: str,
    academic_year: str,
    about_me: str,
    interests: List[str],
    preferred_categories: List[str],
    weekly_availability_hours: int,
    github_url: str,
    portfolio_url: str,
    portfolio_public: bool,
) -> Tuple[bool, str]:
    """Validate and update a student's profile details."""
    full_name = full_name.strip()
    college = college.strip()
    course = course.strip()
    github_url = github_url.strip()
    portfolio_url = portfolio_url.strip()

    if not full_name or not college or not course:
        return False, "Full name, college, and course are required."
    if github_url and not URL_RE.match(github_url):
        return False, "GitHub URL must start with http:// or https://."
    if portfolio_url and not URL_RE.match(portfolio_url):
        return False, "Portfolio URL must start with http:// or https://."

    with db_session() as session:
        profile = session.scalar(
            select(StudentProfile)
            .options(selectinload(StudentProfile.user))
            .where(StudentProfile.user_id == user_id)
        )
        if not profile:
            return False, "Student profile not found."

        profile.user.full_name = full_name
        profile.college = college
        profile.course = course
        profile.academic_year = academic_year.strip()
        profile.about_me = about_me.strip()
        profile.interests = _list_to_csv(interests)
        profile.preferred_categories = _list_to_csv(preferred_categories)
        profile.weekly_availability_hours = max(1, min(60, int(weekly_availability_hours)))
        profile.github_url = github_url
        profile.portfolio_url = portfolio_url
        profile.portfolio_public = bool(portfolio_public)
        return True, "Profile updated successfully."


def save_student_photo(user_id: int, filename: str, content: bytes) -> Tuple[bool, str]:
    """Validate and store a student profile photo safely on disk."""
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        return False, "Allowed image types: PNG, JPG, JPEG, WEBP."
    max_bytes = int(os.getenv("MAX_UPLOAD_MB", "5")) * 1024 * 1024
    if len(content) > max_bytes:
        return False, f"Image exceeds maximum allowed size of {os.getenv('MAX_UPLOAD_MB', '5')} MB."

    UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
    safe_name = f"student_{user_id}_{uuid.uuid4().hex[:8]}{ext}"
    dest = UPLOAD_ROOT / safe_name
    dest.write_bytes(content)

    rel_path = dest.relative_to(BASE_DIR).as_posix() if dest.is_relative_to(BASE_DIR) else dest.as_posix()
    with db_session() as session:
        profile = session.scalar(select(StudentProfile).where(StudentProfile.user_id == user_id))
        if not profile:
            return False, "Student profile not found."
        profile.profile_photo_path = rel_path
    return True, "Profile photo uploaded."


def upsert_student_skill(
    user_id: int,
    skill_name: str,
    proficiency: str,
    category: str = "General",
) -> Tuple[bool, str]:
    """Add or update a student's self-reported skill. Preserves assessed status if already verified."""
    cleaned = skill_name.strip()
    if not cleaned:
        return False, "Skill name cannot be empty."
    if proficiency not in ("Beginner", "Intermediate", "Advanced"):
        return False, "Invalid skill proficiency level."

    with db_session() as session:
        profile = session.scalar(select(StudentProfile).where(StudentProfile.user_id == user_id))
        if not profile:
            return False, "Student profile not found."

        skill = get_or_create_skill(session, cleaned, category=category, is_custom=True)
        existing = session.scalar(
            select(StudentSkill).where(
                StudentSkill.student_id == profile.id,
                StudentSkill.skill_id == skill.id,
            )
        )
        if existing:
            existing.proficiency = proficiency
            # Keep assessed badge intact if already verified via completed project
            return True, f"Updated '{skill.name}' ({proficiency})."

        session.add(
            StudentSkill(
                student_id=profile.id,
                skill_id=skill.id,
                proficiency=proficiency,
                source_type="self_reported",
                verified_project_count=0,
            )
        )
        return True, f"Added '{skill.name}' ({proficiency}) as self-reported skill."


def remove_student_skill(user_id: int, student_skill_id: int) -> Tuple[bool, str]:
    """Remove a self-reported skill from the student's profile. Assessed skills remain protected."""
    with db_session() as session:
        profile = session.scalar(select(StudentProfile).where(StudentProfile.user_id == user_id))
        if not profile:
            return False, "Student profile not found."
        ss = session.scalar(
            select(StudentSkill).where(
                StudentSkill.id == student_skill_id,
                StudentSkill.student_id == profile.id,
            )
        )
        if not ss:
            return False, "Skill entry not found."
        if ss.source_type == "assessed":
            return False, "Assessed skills earned through completed projects cannot be deleted."
        session.delete(ss)
        return True, "Skill removed from profile."


def calculate_profile_completion(profile: Dict) -> Tuple[int, List[str]]:
    """Compute a 0-100 profile completion percentage and list missing recommended fields."""
    checks = [
        (bool(profile.get("college")), "College name"),
        (bool(profile.get("course")), "Course / degree"),
        (bool(profile.get("about_me")), "About me summary"),
        (len(profile.get("skills", [])) >= 3, "At least 3 skills"),
        (len(profile.get("interests", [])) >= 1, "Career interests"),
        (len(profile.get("preferred_categories", [])) >= 1, "Preferred categories"),
        (bool(profile.get("github_url") or profile.get("portfolio_url")), "GitHub or portfolio link"),
    ]
    completed = sum(1 for ok, _ in checks if ok)
    missing = [label for ok, label in checks if not ok]
    pct = int(round((completed / len(checks)) * 100))
    return pct, missing
