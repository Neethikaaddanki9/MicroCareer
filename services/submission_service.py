"""Task workspace, file validation, submission, and resubmission services."""

from __future__ import annotations

import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from database.connection import BASE_DIR, db_session
from database.models import (
    Application,
    EmployerProfile,
    Feedback,
    Project,
    ProjectSkill,
    StudentProfile,
    Submission,
)
from services.notification_service import create_notification

UPLOAD_DIR = BASE_DIR / "uploads" / "submissions"
ALLOWED_EXTENSIONS = {".pdf", ".zip", ".csv", ".xlsx", ".ipynb", ".py", ".md", ".txt", ".png", ".jpg", ".jpeg"}
URL_RE = re.compile(r"^https?://[^\s]+$", re.IGNORECASE)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def validate_submission_attachment(filename: str, content: bytes) -> Tuple[bool, str]:
    """Validate uploaded deliverable file type and maximum allowed size."""
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        allowed_str = ", ".join(sorted(ALLOWED_EXTENSIONS))
        return False, f"File type '{ext or 'unknown'}' is not permitted. Allowed types: {allowed_str}"
    max_mb = int(os.getenv("MAX_UPLOAD_MB", "5"))
    if len(content) > max_mb * 1024 * 1024:
        return False, f"File exceeds the maximum upload limit of {max_mb} MB."
    if len(content) == 0:
        return False, "Uploaded file cannot be empty."
    return True, ""


def _save_attachment(submission_id: int, filename: str, content: bytes) -> Tuple[str, str]:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_base = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(filename).name)
    unique_name = f"sub_{submission_id}_{uuid.uuid4().hex[:8]}_{safe_base}"
    dest = UPLOAD_DIR / unique_name
    dest.write_bytes(content)
    stored = dest.relative_to(BASE_DIR).as_posix() if dest.is_relative_to(BASE_DIR) else dest.as_posix()
    return stored, safe_base


def get_student_tasks(user_id: int) -> List[Dict]:
    """Fetch all accepted projects / task workspaces for a student."""
    with db_session() as session:
        profile = session.scalar(select(StudentProfile).where(StudentProfile.user_id == user_id))
        if not profile:
            return []

        apps = session.scalars(
            select(Application)
            .options(
                selectinload(Application.project).selectinload(Project.employer),
                selectinload(Application.project).selectinload(Project.project_skills).selectinload(ProjectSkill.skill),
                selectinload(Application.submission).selectinload(Submission.feedback_list),
            )
            .where(Application.student_id == profile.id, Application.status == "Accepted")
            .order_by(Application.updated_at.desc())
        ).all()

        tasks: List[Dict] = []
        for app in apps:
            sub = app.submission
            if sub is None:
                sub = Submission(
                    application_id=app.id,
                    student_id=profile.id,
                    project_id=app.project_id,
                    title=f"Submission: {app.project.title}",
                    status="Not Started",
                )
                session.add(sub)
                session.flush()

            feedbacks = sorted(sub.feedback_list, key=lambda f: f.created_at, reverse=True)
            latest_fb = feedbacks[0] if feedbacks else None

            tasks.append(
                {
                    "submission_id": sub.id,
                    "application_id": app.id,
                    "project_id": app.project_id,
                    "project_title": app.project.title,
                    "project_type": app.project.project_type,
                    "category": app.project.category,
                    "difficulty": app.project.difficulty,
                    "instructions": app.project.instructions or app.project.description,
                    "deliverables": app.project.deliverables,
                    "evaluation_criteria": app.project.evaluation_criteria,
                    "deadline": app.project.deadline,
                    "provider_name": app.project.employer.organisation_name
                    if app.project.employer
                    else app.project.provider_label,
                    "required_skills": [ps.skill.name for ps in app.project.project_skills],
                    "title": sub.title,
                    "description": sub.description,
                    "written_explanation": sub.written_explanation,
                    "github_url": sub.github_url,
                    "demo_url": sub.demo_url,
                    "attachment_path": sub.attachment_path,
                    "attachment_name": sub.attachment_name,
                    "status": sub.status,
                    "submitted_at": sub.submitted_at,
                    "updated_at": sub.updated_at,
                    "latest_feedback": {
                        "work_quality_score": latest_fb.work_quality_score,
                        "technical_skill_score": latest_fb.technical_skill_score,
                        "communication_score": latest_fb.communication_score,
                        "timeliness_score": latest_fb.timeliness_score,
                        "overall_score": latest_fb.overall_score,
                        "written_feedback": latest_fb.written_feedback,
                        "improvement_suggestions": latest_fb.improvement_suggestions,
                        "created_at": latest_fb.created_at,
                    }
                    if latest_fb
                    else None,
                }
            )
        return tasks


def save_or_submit_task(
    user_id: int,
    submission_id: int,
    title: str,
    description: str,
    written_explanation: str,
    github_url: str,
    demo_url: str,
    submit_final: bool = True,
    attachment_filename: Optional[str] = None,
    attachment_bytes: Optional[bytes] = None,
) -> Tuple[bool, str]:
    """Validate links/files and save draft or submit/resubmit a student's project deliverable."""
    title = (title or "").strip()
    description = (description or "").strip()
    written_explanation = (written_explanation or "").strip()
    github_url = (github_url or "").strip()
    demo_url = (demo_url or "").strip()

    if github_url and not URL_RE.match(github_url):
        return False, "GitHub repository URL must start with http:// or https://."
    if demo_url and not URL_RE.match(demo_url):
        return False, "Project/Demo URL must start with http:// or https://."

    if submit_final:
        if not title or len(description) < 10:
            return False, "Please provide a submission title and project description (at least 10 characters)."
        if not github_url and not demo_url and not attachment_bytes:
            # We also check inside DB whether an attachment already exists
            pass

    if attachment_bytes is not None and attachment_filename:
        ok_file, file_msg = validate_submission_attachment(attachment_filename, attachment_bytes)
        if not ok_file:
            return False, file_msg

    employer_user_id = None
    project_title = ""
    student_name = ""
    was_revision = False

    with db_session() as session:
        profile = session.scalar(
            select(StudentProfile)
            .options(selectinload(StudentProfile.user))
            .where(StudentProfile.user_id == user_id)
        )
        if not profile:
            return False, "Student profile not found."

        sub = session.scalar(
            select(Submission)
            .options(
                selectinload(Submission.project).selectinload(Project.employer),
            )
            .where(Submission.id == submission_id, Submission.student_id == profile.id)
        )
        if not sub:
            return False, "Submission record not found."
        if sub.status == "Approved":
            return False, "Approved submissions are locked and already added to your portfolio."

        if submit_final and not (github_url or demo_url or attachment_bytes or sub.attachment_path):
            return False, "Provide at least a GitHub URL, Demo URL, or valid file attachment before submitting."

        was_revision = sub.status == "Revision Requested"
        sub.title = title or sub.title
        sub.description = description
        sub.written_explanation = written_explanation
        sub.github_url = github_url
        sub.demo_url = demo_url

        if attachment_bytes is not None and attachment_filename:
            rel_path, safe_name = _save_attachment(sub.id, attachment_filename, attachment_bytes)
            sub.attachment_path = rel_path
            sub.attachment_name = safe_name

        if submit_final:
            sub.status = "Submitted"
            sub.submitted_at = _utcnow()
        elif sub.status in ("Not Started",):
            sub.status = "In Progress"

        project_title = sub.project.title
        student_name = profile.user.full_name
        if sub.project.employer:
            employer_user_id = sub.project.employer.user_id

    if submit_final and employer_user_id:
        action_label = "Resubmitted Revised Work" if was_revision else "New Work Submitted"
        create_notification(
            user_id=employer_user_id,
            title=action_label,
            message=f"{student_name} submitted deliverables for '{project_title}'.",
            notification_type="submission",
            link_page="review_applications",
        )

    if submit_final:
        return True, "Work submitted for review!"
    return True, "Workspace progress saved."


def get_employer_submissions(employer_user_id: int) -> List[Dict]:
    """Fetch all submissions across projects owned by the authenticated employer."""
    with db_session() as session:
        emp = session.scalar(select(EmployerProfile).where(EmployerProfile.user_id == employer_user_id))
        if not emp:
            return []

        rows = session.scalars(
            select(Submission)
            .join(Project, Submission.project_id == Project.id)
            .options(
                selectinload(Submission.project).selectinload(Project.project_skills).selectinload(ProjectSkill.skill),
                selectinload(Submission.student).selectinload(StudentProfile.user),
                selectinload(Submission.feedback_list),
            )
            .where(Project.employer_id == emp.id)
            .order_by(Submission.updated_at.desc())
        ).all()

        return [
            {
                "id": s.id,
                "project_id": s.project_id,
                "project_title": s.project.title,
                "project_skills": [ps.skill.name for ps in s.project.project_skills],
                "student_id": s.student_id,
                "student_name": s.student.user.full_name,
                "title": s.title,
                "description": s.description,
                "written_explanation": s.written_explanation,
                "github_url": s.github_url,
                "demo_url": s.demo_url,
                "attachment_path": s.attachment_path,
                "attachment_name": s.attachment_name,
                "status": s.status,
                "submitted_at": s.submitted_at,
                "feedback_count": len(s.feedback_list),
            }
            for s in rows
        ]
