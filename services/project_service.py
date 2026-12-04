"""Project catalog, employer profile, search/filter, bookmarking, and moderation reporting services."""

from __future__ import annotations

import os
from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from database.connection import db_session
from database.models import Bookmark, EmployerProfile, Project, ProjectSkill, StudentProfile
from services.auth_service import get_or_create_skill


def serialize_project(project: Project) -> Dict:
    """Convert a Project ORM instance into a UI-friendly dictionary."""
    skills = [
        {
            "skill_id": ps.skill_id,
            "name": ps.skill.name,
            "required_proficiency": ps.required_proficiency,
            "is_required": ps.is_required,
        }
        for ps in project.project_skills
    ]
    provider = project.provider_label
    emp_name = ""
    emp_type = ""
    if project.employer:
        emp_name = project.employer.organisation_name
        emp_type = project.employer.organisation_type
        if not provider:
            provider = emp_name

    return {
        "id": project.id,
        "employer_id": project.employer_id,
        "created_by_user_id": project.created_by_user_id,
        "title": project.title,
        "description": project.description,
        "problem_statement": project.problem_statement,
        "objectives": project.objectives,
        "instructions": project.instructions,
        "category": project.category,
        "difficulty": project.difficulty,
        "estimated_duration": project.estimated_duration,
        "duration_weeks": project.duration_weeks,
        "deadline": project.deadline,
        "positions_available": project.positions_available,
        "payment_status": project.payment_status,
        "project_type": project.project_type,
        "requirements": project.requirements,
        "deliverables": project.deliverables,
        "evaluation_criteria": project.evaluation_criteria,
        "provider_label": provider,
        "organisation_name": emp_name or provider,
        "organisation_type": emp_type or ("AI Practice" if project.project_type == "AI-Practice" else "Organisation"),
        "status": project.status,
        "is_demo": project.is_demo,
        "is_reported": project.is_reported,
        "report_reason": project.report_reason,
        "skills": skills,
        "skill_names": [s["name"] for s in skills],
        "created_at": project.created_at,
    }


def list_open_projects(
    search_query: str = "",
    skill_filter: str = "All",
    category_filter: str = "All",
    difficulty_filter: str = "All",
    duration_filter: str = "All",
    project_type_filter: str = "All",
    include_practice: bool = True,
) -> List[Dict]:
    """Query open projects with multi-criteria search and filtering."""
    with db_session() as session:
        stmt = (
            select(Project)
            .options(
                selectinload(Project.project_skills).selectinload(ProjectSkill.skill),
                selectinload(Project.employer),
            )
            .where(Project.status == "open")
            .order_by(Project.created_at.desc())
        )
        rows = session.scalars(stmt).all()
        projects = [serialize_project(p) for p in rows]

    filtered: List[Dict] = []
    q = (search_query or "").strip().lower()
    for p in projects:
        if not include_practice and p["project_type"] == "AI-Practice":
            continue
        if q:
            haystack = " ".join(
                [
                    p["title"],
                    p["description"],
                    p["category"],
                    p["provider_label"],
                    " ".join(p["skill_names"]),
                ]
            ).lower()
            if q not in haystack:
                continue
        if skill_filter != "All":
            if skill_filter.lower() not in [s.lower() for s in p["skill_names"]]:
                continue
        if category_filter != "All" and p["category"] != category_filter:
            continue
        if difficulty_filter != "All" and p["difficulty"] != difficulty_filter:
            continue
        if project_type_filter != "All" and p["project_type"] != project_type_filter:
            continue
        if duration_filter != "All":
            weeks = p["duration_weeks"]
            if duration_filter == "1 Week or less" and weeks > 1:
                continue
            elif duration_filter == "2-3 Weeks" and not (2 <= weeks <= 3):
                continue
            elif duration_filter == "4+ Weeks" and weeks < 4:
                continue
        filtered.append(p)
    return filtered


def get_project_by_id(project_id: int) -> Optional[Dict]:
    """Fetch a single project with its required skills and provider."""
    with db_session() as session:
        proj = session.scalar(
            select(Project)
            .options(
                selectinload(Project.project_skills).selectinload(ProjectSkill.skill),
                selectinload(Project.employer),
            )
            .where(Project.id == project_id)
        )
        return serialize_project(proj) if proj else None


def get_student_bookmarks(user_id: int) -> List[int]:
    """Return list of bookmarked project IDs for the student."""
    with db_session() as session:
        profile = session.scalar(select(StudentProfile).where(StudentProfile.user_id == user_id))
        if not profile:
            return []
        ids = session.scalars(select(Bookmark.project_id).where(Bookmark.student_id == profile.id)).all()
        return list(ids)


def toggle_bookmark(user_id: int, project_id: int) -> Tuple[bool, str]:
    """Add or remove a project bookmark for a student."""
    with db_session() as session:
        profile = session.scalar(select(StudentProfile).where(StudentProfile.user_id == user_id))
        if not profile:
            return False, "Student profile not found."
        existing = session.scalar(
            select(Bookmark).where(Bookmark.student_id == profile.id, Bookmark.project_id == project_id)
        )
        if existing:
            session.delete(existing)
            return False, "Removed from saved projects."
        session.add(Bookmark(student_id=profile.id, project_id=project_id))
        return True, "Project saved to bookmarks."


def report_project(project_id: int, reason: str) -> Tuple[bool, str]:
    """Flag a project listing for admin moderation review."""
    reason = reason.strip()
    if len(reason) < 5:
        return False, "Please provide a brief reason for reporting this listing."
    with db_session() as session:
        proj = session.scalar(select(Project).where(Project.id == project_id))
        if not proj:
            return False, "Project not found."
        proj.is_reported = True
        proj.report_reason = reason
        return True, "Listing reported to platform administrators for review."


def get_employer_profile_by_user(user_id: int) -> Optional[Dict]:
    """Fetch an employer's organisation profile."""
    with db_session() as session:
        emp = session.scalar(
            select(EmployerProfile)
            .options(selectinload(EmployerProfile.user))
            .where(EmployerProfile.user_id == user_id)
        )
        if not emp:
            return None
        return {
            "employer_id": emp.id,
            "user_id": emp.user_id,
            "full_name": emp.user.full_name,
            "email": emp.user.email,
            "organisation_name": emp.organisation_name,
            "organisation_type": emp.organisation_type,
            "organisation_description": emp.organisation_description,
            "website_url": emp.website_url,
            "location": emp.location,
            "approval_status": emp.approval_status,
            "is_demo": emp.is_demo,
        }


def update_employer_profile(
    user_id: int,
    full_name: str,
    organisation_name: str,
    organisation_type: str,
    organisation_description: str,
    website_url: str,
    location: str,
) -> Tuple[bool, str]:
    """Update employer contact & organisation details."""
    if not full_name.strip() or not organisation_name.strip():
        return False, "Contact name and organisation name are required."
    with db_session() as session:
        emp = session.scalar(
            select(EmployerProfile)
            .options(selectinload(EmployerProfile.user))
            .where(EmployerProfile.user_id == user_id)
        )
        if not emp:
            return False, "Employer profile not found."
        emp.user.full_name = full_name.strip()
        emp.organisation_name = organisation_name.strip()
        emp.organisation_type = organisation_type.strip()
        emp.organisation_description = organisation_description.strip()
        emp.website_url = website_url.strip()
        emp.location = location.strip()
        return True, "Organisation profile updated successfully."


def get_employer_projects(user_id: int) -> List[Dict]:
    """Return all projects belonging to the authenticated employer."""
    with db_session() as session:
        emp = session.scalar(select(EmployerProfile).where(EmployerProfile.user_id == user_id))
        if not emp:
            return []
        rows = session.scalars(
            select(Project)
            .options(
                selectinload(Project.project_skills).selectinload(ProjectSkill.skill),
                selectinload(Project.employer),
            )
            .where(Project.employer_id == emp.id)
            .order_by(Project.created_at.desc())
        ).all()
        return [serialize_project(p) for p in rows]


def create_or_update_employer_project(
    user_id: int,
    title: str,
    description: str,
    category: str,
    required_skills: List[str],
    difficulty: str,
    estimated_duration: str,
    duration_weeks: int,
    deadline: str,
    positions_available: int,
    payment_status: str,
    deliverables: str,
    evaluation_criteria: str,
    requirements: str = "",
    save_as_draft: bool = False,
    project_id: Optional[int] = None,
) -> Tuple[bool, str, Optional[int]]:
    """Create a new employer project or update an existing owned project."""
    title = title.strip()
    description = description.strip()
    if not title or not description:
        return False, "Project title and description are required.", None
    if not required_skills:
        return False, "Please select or enter at least one required skill.", None

    require_project_approval = os.getenv("REQUIRE_PROJECT_APPROVAL", "true").lower() == "true"

    with db_session() as session:
        emp = session.scalar(select(EmployerProfile).where(EmployerProfile.user_id == user_id))
        if not emp:
            return False, "Employer profile not found.", None

        if not save_as_draft and emp.approval_status != "approved":
            return (
                False,
                "Your organisation account is pending admin approval. You can save projects as Drafts until approved.",
                None,
            )

        if save_as_draft:
            target_status = "draft"
        elif require_project_approval:
            target_status = "pending_approval"
        else:
            target_status = "open"

        if project_id is not None:
            proj = session.scalar(
                select(Project)
                .options(selectinload(Project.project_skills))
                .where(Project.id == project_id, Project.employer_id == emp.id)
            )
            if not proj:
                return False, "Project not found or you do not have permission to edit it.", None
        else:
            proj = Project(
                employer_id=emp.id,
                created_by_user_id=user_id,
                project_type="Real-Business",
                is_demo=emp.is_demo,
            )
            session.add(proj)

        proj.title = title
        proj.description = description
        proj.problem_statement = description
        proj.category = category
        proj.difficulty = difficulty
        proj.estimated_duration = estimated_duration.strip() or f"{duration_weeks} Weeks"
        proj.duration_weeks = max(1, int(duration_weeks))
        proj.deadline = deadline.strip()
        proj.positions_available = max(1, int(positions_available))
        proj.payment_status = payment_status
        proj.deliverables = deliverables.strip()
        proj.evaluation_criteria = evaluation_criteria.strip()
        proj.requirements = requirements.strip()
        proj.provider_label = emp.organisation_name
        proj.status = target_status
        session.flush()

        # Replace skill requirements cleanly
        for existing_ps in list(proj.project_skills):
            session.delete(existing_ps)
        session.flush()

        seen = set()
        for sk_name in required_skills:
            cleaned = sk_name.strip()
            if not cleaned or cleaned.lower() in seen:
                continue
            seen.add(cleaned.lower())
            sk = get_or_create_skill(session, cleaned, category=category, is_custom=True)
            session.add(
                ProjectSkill(
                    project_id=proj.id,
                    skill_id=sk.id,
                    required_proficiency=difficulty,
                    is_required=True,
                )
            )
        session.flush()

        msg_map = {
            "draft": "Project saved as draft.",
            "pending_approval": "Project submitted for admin approval.",
            "open": "Project published and now open for applications!",
        }
        return True, msg_map.get(target_status, "Project saved."), proj.id


def close_employer_project(user_id: int, project_id: int) -> Tuple[bool, str]:
    """Allow an employer to close one of their own projects."""
    with db_session() as session:
        emp = session.scalar(select(EmployerProfile).where(EmployerProfile.user_id == user_id))
        if not emp:
            return False, "Employer profile not found."
        proj = session.scalar(select(Project).where(Project.id == project_id, Project.employer_id == emp.id))
        if not proj:
            return False, "Project not found or unauthorized."
        proj.status = "closed"
        return True, "Project closed."
