"""Student portfolio retrieval and privacy-safe public sharing service."""

from __future__ import annotations

from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from database.connection import db_session
from database.models import (
    Feedback,
    PortfolioItem,
    Project,
    StudentProfile,
    StudentSkill,
    Submission,
)


def _serialize_portfolio_data(profile: StudentProfile, include_private: bool = False) -> Dict:
    items = sorted(profile.portfolio_items, key=lambda x: x.completed_at, reverse=True)
    serialized_items: List[Dict] = []

    for item in items:
        fb_list = sorted(item.submission.feedback_list, key=lambda f: f.created_at, reverse=True)
        latest_fb = fb_list[0] if fb_list else None
        serialized_items.append(
            {
                "id": item.id,
                "project_id": item.project_id,
                "title": item.title,
                "summary": item.summary,
                "category": item.project.category if item.project else "",
                "project_type": item.project.project_type if item.project else "",
                "difficulty": item.project.difficulty if item.project else "",
                "provider": item.project.employer.organisation_name
                if (item.project and item.project.employer)
                else (item.project.provider_label if item.project else ""),
                "skills_demonstrated": [s.strip() for s in item.skills_demonstrated.split(",") if s.strip()],
                "github_url": item.github_url,
                "demo_url": item.demo_url,
                "overall_score": item.overall_score,
                "feedback_excerpt": item.feedback_excerpt,
                "rubric": {
                    "work_quality": latest_fb.work_quality_score,
                    "technical_skill": latest_fb.technical_skill_score,
                    "communication": latest_fb.communication_score,
                    "timeliness": latest_fb.timeliness_score,
                    "suggestions": latest_fb.improvement_suggestions,
                }
                if latest_fb
                else None,
                "is_featured": item.is_featured,
                "completed_at": item.completed_at,
            }
        )

    assessed_skills = [
        {
            "name": ss.skill.name,
            "proficiency": ss.proficiency,
            "verified_project_count": ss.verified_project_count,
        }
        for ss in profile.skills
        if ss.source_type == "assessed"
    ]
    self_reported_skills = [
        {
            "name": ss.skill.name,
            "proficiency": ss.proficiency,
        }
        for ss in profile.skills
        if ss.source_type == "self_reported"
    ]

    data = {
        "full_name": profile.user.full_name,
        "college": profile.college,
        "course": profile.course,
        "academic_year": profile.academic_year,
        "about_me": profile.about_me,
        "github_url": profile.github_url,
        "portfolio_url": profile.portfolio_url,
        "profile_photo_path": profile.profile_photo_path,
        "portfolio_public": profile.portfolio_public,
        "portfolio_slug": profile.portfolio_slug,
        "assessed_skills": assessed_skills,
        "self_reported_skills": self_reported_skills,
        "items": serialized_items,
    }
    if include_private:
        data["email"] = profile.user.email
    return data


def get_student_portfolio_by_user(user_id: int) -> Optional[Dict]:
    """Load the authenticated student's own portfolio."""
    with db_session() as session:
        profile = session.scalar(
            select(StudentProfile)
            .options(
                selectinload(StudentProfile.user),
                selectinload(StudentProfile.skills).selectinload(StudentSkill.skill),
                selectinload(StudentProfile.portfolio_items)
                .selectinload(PortfolioItem.project)
                .selectinload(Project.employer),
                selectinload(StudentProfile.portfolio_items)
                .selectinload(PortfolioItem.submission)
                .selectinload(Submission.feedback_list),
            )
            .where(StudentProfile.user_id == user_id)
        )
        if not profile:
            return None
        return _serialize_portfolio_data(profile, include_private=True)


def get_public_portfolio_by_slug(slug: str) -> Optional[Dict]:
    """Load a public student portfolio by slug without exposing private account information."""
    cleaned = (slug or "").strip()
    if not cleaned:
        return None
    with db_session() as session:
        profile = session.scalar(
            select(StudentProfile)
            .options(
                selectinload(StudentProfile.user),
                selectinload(StudentProfile.skills).selectinload(StudentSkill.skill),
                selectinload(StudentProfile.portfolio_items)
                .selectinload(PortfolioItem.project)
                .selectinload(Project.employer),
                selectinload(StudentProfile.portfolio_items)
                .selectinload(PortfolioItem.submission)
                .selectinload(Submission.feedback_list),
            )
            .where(StudentProfile.portfolio_slug == cleaned)
        )
        if not profile or not profile.portfolio_public or not profile.user.is_active:
            return None
        return _serialize_portfolio_data(profile, include_private=False)
