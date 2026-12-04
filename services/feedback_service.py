"""Rubric-based evaluation, feedback, skill verification, and portfolio promotion service."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Tuple

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from database.connection import db_session
from database.models import (
    EmployerProfile,
    Feedback,
    PortfolioItem,
    Project,
    ProjectSkill,
    StudentProfile,
    StudentSkill,
    Submission,
    User,
)
from services.notification_service import create_notification

PROFICIENCY_RANK = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def submit_evaluation_feedback(
    reviewer_user_id: int,
    submission_id: int,
    work_quality_score: int,
    technical_skill_score: int,
    communication_score: int,
    timeliness_score: int,
    written_feedback: str,
    improvement_suggestions: str,
    decision: str,  # "Approved" | "Revision Requested" | "Under Review"
) -> Tuple[bool, str]:
    """Save rubric feedback, update submission status, and promote verified skills & portfolio on approval."""
    if decision not in ("Approved", "Revision Requested", "Under Review"):
        return False, "Invalid evaluation decision."

    scores = [work_quality_score, technical_skill_score, communication_score, timeliness_score]
    if any(not (1 <= int(s) <= 5) for s in scores):
        return False, "All rubric scores must be between 1 and 5."

    written_feedback = (written_feedback or "").strip()
    if len(written_feedback) < 10:
        return False, "Please provide constructive written feedback (at least 10 characters)."

    overall = round(sum(int(s) for s in scores) / 4.0, 2)
    student_user_id = None
    project_title = ""

    with db_session() as session:
        reviewer = session.scalar(select(User).where(User.id == reviewer_user_id))
        if not reviewer or reviewer.role not in ("employer", "admin"):
            return False, "Only authorised employers or platform mentors/admins can evaluate submissions."

        sub = session.scalar(
            select(Submission)
            .options(
                selectinload(Submission.project).selectinload(Project.employer),
                selectinload(Submission.project).selectinload(Project.project_skills).selectinload(ProjectSkill.skill),
                selectinload(Submission.student),
                selectinload(Submission.portfolio_item),
            )
            .where(Submission.id == submission_id)
        )
        if not sub:
            return False, "Submission not found."

        if reviewer.role == "employer":
            emp = session.scalar(select(EmployerProfile).where(EmployerProfile.user_id == reviewer_user_id))
            if not emp or sub.project.employer_id != emp.id:
                return False, "You are not authorised to evaluate submissions for this project."

        if sub.status in ("Not Started", "In Progress"):
            return False, "The student has not submitted deliverables for review yet."

        skill_names = [ps.skill.name for ps in sub.project.project_skills]

        fb = Feedback(
            submission_id=sub.id,
            reviewer_user_id=reviewer_user_id,
            work_quality_score=int(work_quality_score),
            technical_skill_score=int(technical_skill_score),
            communication_score=int(communication_score),
            timeliness_score=int(timeliness_score),
            overall_score=overall,
            written_feedback=written_feedback,
            improvement_suggestions=(improvement_suggestions or "").strip(),
            assessed_skills=", ".join(skill_names),
        )
        session.add(fb)

        sub.status = decision
        student_user_id = sub.student.user_id
        project_title = sub.project.title

        if decision == "Approved":
            # Promote project skills to 'assessed' on the student's profile
            project_difficulty = sub.project.difficulty or "Beginner"
            for ps in sub.project.project_skills:
                existing_ss = session.scalar(
                    select(StudentSkill).where(
                        StudentSkill.student_id == sub.student_id,
                        StudentSkill.skill_id == ps.skill_id,
                    )
                )
                if existing_ss:
                    existing_ss.source_type = "assessed"
                    existing_ss.verified_project_count += 1
                    if PROFICIENCY_RANK.get(project_difficulty, 1) > PROFICIENCY_RANK.get(
                        existing_ss.proficiency, 1
                    ):
                        existing_ss.proficiency = project_difficulty
                else:
                    session.add(
                        StudentSkill(
                            student_id=sub.student_id,
                            skill_id=ps.skill_id,
                            proficiency=project_difficulty,
                            source_type="assessed",
                            verified_project_count=1,
                        )
                    )

            # Create or update portfolio item
            if sub.portfolio_item is None:
                session.add(
                    PortfolioItem(
                        student_id=sub.student_id,
                        submission_id=sub.id,
                        project_id=sub.project_id,
                        title=sub.title or sub.project.title,
                        summary=sub.description or sub.project.description,
                        skills_demonstrated=", ".join(skill_names),
                        github_url=sub.github_url,
                        demo_url=sub.demo_url,
                        overall_score=overall,
                        feedback_excerpt=written_feedback[:400],
                        is_featured=True,
                        completed_at=_utcnow(),
                    )
                )
            else:
                sub.portfolio_item.overall_score = overall
                sub.portfolio_item.feedback_excerpt = written_feedback[:400]
                sub.portfolio_item.github_url = sub.github_url
                sub.portfolio_item.demo_url = sub.demo_url

    if student_user_id:
        notif_title = {
            "Approved": "Submission Approved & Added to Portfolio",
            "Revision Requested": "Revision Requested on Submission",
            "Under Review": "Submission Feedback Posted",
        }.get(decision, "Submission Reviewed")
        notif_type = "success" if decision == "Approved" else ("warning" if decision == "Revision Requested" else "info")
        target = "portfolio" if decision == "Approved" else "submissions"
        create_notification(
            user_id=student_user_id,
            title=notif_title,
            message=f"'{project_title}' scored {overall}/5.0 ({decision}).",
            notification_type=notif_type,
            link_page=target,
        )

    return True, f"Evaluation saved ({decision}, overall score {overall}/5.0)."


def get_practice_submissions_for_mentor() -> List[Dict]:
    """List submitted AI-Practice deliverables so admins/mentors can review and score them."""
    with db_session() as session:
        rows = session.scalars(
            select(Submission)
            .join(Project, Submission.project_id == Project.id)
            .options(
                selectinload(Submission.project).selectinload(Project.project_skills).selectinload(ProjectSkill.skill),
                selectinload(Submission.student).selectinload(StudentProfile.user),
            )
            .where(
                Project.project_type == "AI-Practice",
                Submission.status.in_(["Submitted", "Under Review", "Revision Requested"]),
            )
            .order_by(Submission.updated_at.desc())
        ).all()
        return [
            {
                "id": s.id,
                "project_title": s.project.title,
                "student_name": s.student.user.full_name,
                "title": s.title,
                "description": s.description,
                "written_explanation": s.written_explanation,
                "github_url": s.github_url,
                "demo_url": s.demo_url,
                "attachment_name": s.attachment_name,
                "status": s.status,
                "submitted_at": s.submitted_at,
            }
            for s in rows
        ]
