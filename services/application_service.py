"""Project application management for students and employers."""

from __future__ import annotations

import re
from typing import Dict, List, Tuple

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from database.connection import db_session
from database.models import (
    Application,
    EmployerProfile,
    Project,
    ProjectSkill,
    StudentProfile,
    StudentSkill,
    Submission,
)
from services.notification_service import create_notification

URL_RE = re.compile(r"^https?://[^\s]+$", re.IGNORECASE)


def apply_to_project(
    user_id: int,
    project_id: int,
    message: str,
    relevant_skills: str,
    portfolio_link: str = "",
) -> Tuple[bool, str]:
    """Submit a student application to an open project, preventing duplicates."""
    message = (message or "").strip()
    relevant_skills = (relevant_skills or "").strip()
    portfolio_link = (portfolio_link or "").strip()

    if len(message) < 10:
        return False, "Please include a short application message (at least 10 characters)."
    if portfolio_link and not URL_RE.match(portfolio_link):
        return False, "Portfolio link must start with http:// or https://."

    employer_user_id = None
    project_title = ""
    student_name = ""
    is_practice = False

    with db_session() as session:
        profile = session.scalar(
            select(StudentProfile)
            .options(selectinload(StudentProfile.user))
            .where(StudentProfile.user_id == user_id)
        )
        if not profile:
            return False, "Student profile not found."

        project = session.scalar(
            select(Project)
            .options(selectinload(Project.employer))
            .where(Project.id == project_id)
        )
        if not project or project.status != "open":
            return False, "This project is not currently open for applications."

        existing = session.scalar(
            select(Application).where(
                Application.student_id == profile.id,
                Application.project_id == project_id,
            )
        )
        if existing:
            return False, f"You have already applied to this project (current status: {existing.status})."

        is_practice = project.project_type == "AI-Practice"
        initial_status = "Accepted" if is_practice else "Applied"

        app = Application(
            student_id=profile.id,
            project_id=project.id,
            message=message,
            relevant_skills=relevant_skills,
            portfolio_link=portfolio_link or profile.github_url or profile.portfolio_url or "",
            status=initial_status,
        )
        session.add(app)
        session.flush()

        if initial_status == "Accepted":
            session.add(
                Submission(
                    application_id=app.id,
                    student_id=profile.id,
                    project_id=project.id,
                    title=f"Submission: {project.title}",
                    status="Not Started",
                )
            )

        project_title = project.title
        student_name = profile.user.full_name
        if project.employer:
            employer_user_id = project.employer.user_id

    if employer_user_id:
        create_notification(
            user_id=employer_user_id,
            title="New Student Application",
            message=f"{student_name} applied to '{project_title}'.",
            notification_type="application",
            link_page="review_applications",
        )

    if is_practice:
        return True, "Enrolled in practice project! Open Task Workspace to begin."
    return True, "Application submitted successfully!"


def get_student_applications(user_id: int) -> List[Dict]:
    """Return all applications submitted by a student with project and provider info."""
    with db_session() as session:
        profile = session.scalar(select(StudentProfile).where(StudentProfile.user_id == user_id))
        if not profile:
            return []
        rows = session.scalars(
            select(Application)
            .options(
                selectinload(Application.project).selectinload(Project.employer),
                selectinload(Application.submission),
            )
            .where(Application.student_id == profile.id)
            .order_by(Application.applied_at.desc())
        ).all()

        return [
            {
                "id": a.id,
                "project_id": a.project_id,
                "project_title": a.project.title,
                "project_type": a.project.project_type,
                "category": a.project.category,
                "difficulty": a.project.difficulty,
                "provider_name": a.project.employer.organisation_name
                if a.project.employer
                else a.project.provider_label,
                "message": a.message,
                "relevant_skills": a.relevant_skills,
                "portfolio_link": a.portfolio_link,
                "status": a.status,
                "submission_status": a.submission.status if a.submission else None,
                "applied_at": a.applied_at,
                "updated_at": a.updated_at,
            }
            for a in rows
        ]


def withdraw_application(user_id: int, application_id: int) -> Tuple[bool, str]:
    """Allow a student to withdraw a pending application."""
    with db_session() as session:
        profile = session.scalar(select(StudentProfile).where(StudentProfile.user_id == user_id))
        if not profile:
            return False, "Student profile not found."
        app = session.scalar(
            select(Application).where(
                Application.id == application_id,
                Application.student_id == profile.id,
            )
        )
        if not app:
            return False, "Application not found."
        if app.status in ("Accepted", "Rejected", "Withdrawn"):
            return False, f"Cannot withdraw an application that is already '{app.status}'."
        app.status = "Withdrawn"
        return True, "Application withdrawn."


def get_employer_applications(user_id: int) -> List[Dict]:
    """Return all applications received across an employer's own projects."""
    with db_session() as session:
        emp = session.scalar(select(EmployerProfile).where(EmployerProfile.user_id == user_id))
        if not emp:
            return []
        rows = session.scalars(
            select(Application)
            .join(Project, Application.project_id == Project.id)
            .options(
                selectinload(Application.project).selectinload(Project.project_skills).selectinload(ProjectSkill.skill),
                selectinload(Application.student).selectinload(StudentProfile.user),
                selectinload(Application.student).selectinload(StudentProfile.skills).selectinload(StudentSkill.skill),
                selectinload(Application.submission),
            )
            .where(Project.employer_id == emp.id)
            .order_by(Application.applied_at.desc())
        ).all()

        results: List[Dict] = []
        for a in rows:
            student_skills = [
                {
                    "name": ss.skill.name,
                    "proficiency": ss.proficiency,
                    "source_type": ss.source_type,
                }
                for ss in a.student.skills
            ]
            results.append(
                {
                    "id": a.id,
                    "project_id": a.project_id,
                    "project_title": a.project.title,
                    "project_difficulty": a.project.difficulty,
                    "student_id": a.student_id,
                    "student_user_id": a.student.user_id,
                    "student_name": a.student.user.full_name,
                    "college": a.student.college,
                    "course": a.student.course,
                    "academic_year": a.student.academic_year,
                    "student_skills": student_skills,
                    "message": a.message,
                    "relevant_skills": a.relevant_skills,
                    "portfolio_link": a.portfolio_link,
                    "status": a.status,
                    "submission_id": a.submission.id if a.submission else None,
                    "submission_status": a.submission.status if a.submission else None,
                    "applied_at": a.applied_at,
                }
            )
        return results


def update_application_status(
    employer_user_id: int,
    application_id: int,
    new_status: str,
) -> Tuple[bool, str]:
    """Allow an employer to move an application to Under Review, Accepted, or Rejected."""
    if new_status not in ("Under Review", "Accepted", "Rejected"):
        return False, "Invalid application status."

    student_user_id = None
    project_title = ""

    with db_session() as session:
        emp = session.scalar(select(EmployerProfile).where(EmployerProfile.user_id == employer_user_id))
        if not emp:
            return False, "Employer profile not found."

        app = session.scalar(
            select(Application)
            .join(Project, Application.project_id == Project.id)
            .options(
                selectinload(Application.project),
                selectinload(Application.student),
                selectinload(Application.submission),
            )
            .where(Application.id == application_id, Project.employer_id == emp.id)
        )
        if not app:
            return False, "Application not found or you do not own this project."
        if app.status == "Withdrawn":
            return False, "Cannot update an application that the student has withdrawn."

        app.status = new_status
        if new_status == "Accepted" and app.submission is None:
            session.add(
                Submission(
                    application_id=app.id,
                    student_id=app.student_id,
                    project_id=app.project_id,
                    title=f"Submission: {app.project.title}",
                    status="Not Started",
                )
            )
        student_user_id = app.student.user_id
        project_title = app.project.title

    if student_user_id:
        notif_type = "success" if new_status == "Accepted" else ("warning" if new_status == "Rejected" else "info")
        target_page = "submissions" if new_status == "Accepted" else "applications"
        create_notification(
            user_id=student_user_id,
            title=f"Application {new_status}",
            message=f"Your application for '{project_title}' is now: {new_status}.",
            notification_type=notif_type,
            link_page=target_page,
        )

    return True, f"Application updated to '{new_status}'."
