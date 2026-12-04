"""Protected platform administration, moderation, and audit logging service."""

from __future__ import annotations

from typing import Dict, List, Tuple

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from database.connection import db_session
from database.models import (
    AdminAuditLog,
    Application,
    EmployerProfile,
    Project,
    ProjectSkill,
    StudentProfile,
    Submission,
    User,
)
from services.notification_service import create_notification


def _require_admin(session, admin_user_id: int) -> User:
    admin = session.scalar(select(User).where(User.id == admin_user_id, User.role == "admin", User.is_active.is_(True)))
    if not admin:
        raise PermissionError("Unauthorised: Administrator privileges required.")
    return admin


def _log_action(session, admin_user_id: int, action: str, target_type: str, target_id: int, details: str) -> None:
    session.add(
        AdminAuditLog(
            admin_user_id=admin_user_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            details=details,
        )
    )


def get_platform_stats(admin_user_id: int) -> Dict:
    """Return high-level platform counts for the admin overview."""
    with db_session() as session:
        _require_admin(session, admin_user_id)
        return {
            "total_students": int(session.scalar(select(func.count(StudentProfile.id))) or 0),
            "total_employers": int(session.scalar(select(func.count(EmployerProfile.id))) or 0),
            "pending_employers": int(
                session.scalar(
                    select(func.count(EmployerProfile.id)).where(EmployerProfile.approval_status == "pending")
                )
                or 0
            ),
            "total_projects": int(session.scalar(select(func.count(Project.id))) or 0),
            "open_projects": int(
                session.scalar(select(func.count(Project.id)).where(Project.status == "open")) or 0
            ),
            "pending_projects": int(
                session.scalar(select(func.count(Project.id)).where(Project.status == "pending_approval")) or 0
            ),
            "reported_projects": int(
                session.scalar(select(func.count(Project.id)).where(Project.is_reported.is_(True))) or 0
            ),
            "total_applications": int(session.scalar(select(func.count(Application.id))) or 0),
            "total_submissions": int(session.scalar(select(func.count(Submission.id))) or 0),
            "approved_submissions": int(
                session.scalar(select(func.count(Submission.id)).where(Submission.status == "Approved")) or 0
            ),
        }


def list_all_employers(admin_user_id: int) -> List[Dict]:
    """List all employer accounts and their approval status."""
    with db_session() as session:
        _require_admin(session, admin_user_id)
        rows = session.scalars(
            select(EmployerProfile)
            .options(selectinload(EmployerProfile.user), selectinload(EmployerProfile.projects))
            .order_by(EmployerProfile.created_at.desc())
        ).all()
        return [
            {
                "employer_id": e.id,
                "user_id": e.user_id,
                "full_name": e.user.full_name,
                "email": e.user.email,
                "organisation_name": e.organisation_name,
                "organisation_type": e.organisation_type,
                "description": e.organisation_description,
                "approval_status": e.approval_status,
                "is_active": e.user.is_active,
                "is_demo": e.is_demo,
                "project_count": len(e.projects),
                "created_at": e.created_at,
            }
            for e in rows
        ]


def set_employer_approval(admin_user_id: int, employer_id: int, status: str) -> Tuple[bool, str]:
    """Approve or reject an employer account and record an audit log."""
    if status not in ("approved", "rejected", "pending"):
        return False, "Invalid approval status."

    target_user_id = None
    org_name = ""
    with db_session() as session:
        _require_admin(session, admin_user_id)
        emp = session.scalar(
            select(EmployerProfile).options(selectinload(EmployerProfile.user)).where(EmployerProfile.id == employer_id)
        )
        if not emp:
            return False, "Employer profile not found."
        emp.approval_status = status
        target_user_id = emp.user_id
        org_name = emp.organisation_name
        _log_action(
            session,
            admin_user_id,
            f"employer_{status}",
            "employer_profile",
            emp.id,
            f"Set approval status of '{org_name}' to {status}.",
        )

    if target_user_id:
        create_notification(
            user_id=target_user_id,
            title=f"Organisation Account {status.title()}",
            message=f"Your organisation '{org_name}' status is now: {status}.",
            notification_type="success" if status == "approved" else "warning",
            link_page="employer_dashboard",
        )
    return True, f"Employer '{org_name}' updated to '{status}'."


def list_all_projects_admin(admin_user_id: int) -> List[Dict]:
    """List all projects for moderation, approval, or report management."""
    with db_session() as session:
        _require_admin(session, admin_user_id)
        rows = session.scalars(
            select(Project)
            .options(
                selectinload(Project.employer),
                selectinload(Project.project_skills).selectinload(ProjectSkill.skill),
                selectinload(Project.applications),
            )
            .order_by(Project.created_at.desc())
        ).all()
        return [
            {
                "id": p.id,
                "title": p.title,
                "category": p.category,
                "difficulty": p.difficulty,
                "project_type": p.project_type,
                "payment_status": p.payment_status,
                "provider": p.employer.organisation_name if p.employer else p.provider_label,
                "status": p.status,
                "is_demo": p.is_demo,
                "is_reported": p.is_reported,
                "report_reason": p.report_reason,
                "applications_count": len(p.applications),
                "skills": [ps.skill.name for ps in p.project_skills],
                "created_at": p.created_at,
            }
            for p in rows
        ]


def moderate_project(admin_user_id: int, project_id: int, action: str) -> Tuple[bool, str]:
    """Approve, reject, close, or clear report flags on a project listing."""
    valid = {"open", "rejected", "closed", "clear_report"}
    if action not in valid:
        return False, "Invalid moderation action."

    owner_user_id = None
    proj_title = ""
    with db_session() as session:
        _require_admin(session, admin_user_id)
        proj = session.scalar(
            select(Project).options(selectinload(Project.employer)).where(Project.id == project_id)
        )
        if not proj:
            return False, "Project not found."

        proj_title = proj.title
        owner_user_id = proj.employer.user_id if proj.employer else proj.created_by_user_id

        if action == "clear_report":
            proj.is_reported = False
            proj.report_reason = ""
            msg = f"Cleared report flag on '{proj_title}'."
        else:
            proj.status = action
            if action in ("rejected", "closed"):
                proj.is_reported = False
            msg = f"Set project '{proj_title}' status to '{action}'."

        _log_action(session, admin_user_id, f"project_{action}", "project", proj.id, msg)

    if owner_user_id and action in ("open", "rejected", "closed"):
        create_notification(
            user_id=owner_user_id,
            title=f"Project Listing Update: {action.title()}",
            message=f"Project '{proj_title}' has been set to '{action}' by platform moderation.",
            notification_type="success" if action == "open" else "warning",
            link_page="manage_projects",
        )
    return True, msg


def list_all_users_admin(admin_user_id: int) -> List[Dict]:
    """List all registered users across roles."""
    with db_session() as session:
        _require_admin(session, admin_user_id)
        users = session.scalars(select(User).order_by(User.created_at.desc())).all()
        return [
            {
                "id": u.id,
                "full_name": u.full_name,
                "email": u.email,
                "role": u.role,
                "is_active": u.is_active,
                "created_at": u.created_at,
            }
            for u in users
        ]


def toggle_user_active(admin_user_id: int, target_user_id: int, active: bool) -> Tuple[bool, str]:
    """Activate or deactivate a non-self user account."""
    if admin_user_id == target_user_id and not active:
        return False, "You cannot deactivate your own administrator account."

    with db_session() as session:
        _require_admin(session, admin_user_id)
        user = session.scalar(select(User).where(User.id == target_user_id))
        if not user:
            return False, "User not found."
        user.is_active = bool(active)
        state = "activated" if active else "deactivated"
        _log_action(
            session,
            admin_user_id,
            f"user_{state}",
            "user",
            user.id,
            f"{state.title()} {user.role} account ({user.email}).",
        )
        return True, f"Account '{user.email}' {state}."


def list_recent_applications_admin(admin_user_id: int, limit: int = 50) -> List[Dict]:
    """Monitor recent student applications across the platform."""
    with db_session() as session:
        _require_admin(session, admin_user_id)
        rows = session.scalars(
            select(Application)
            .options(
                selectinload(Application.student).selectinload(StudentProfile.user),
                selectinload(Application.project),
            )
            .order_by(Application.applied_at.desc())
            .limit(limit)
        ).all()
        return [
            {
                "id": a.id,
                "student": a.student.user.full_name,
                "project": a.project.title,
                "project_type": a.project.project_type,
                "status": a.status,
                "applied_at": a.applied_at,
            }
            for a in rows
        ]


def get_audit_logs(admin_user_id: int, limit: int = 100) -> List[Dict]:
    """Retrieve recent administrator audit log entries."""
    with db_session() as session:
        _require_admin(session, admin_user_id)
        logs = session.scalars(
            select(AdminAuditLog).order_by(AdminAuditLog.created_at.desc()).limit(limit)
        ).all()
        admin_ids = {l.admin_user_id for l in logs}
        admins = {}
        if admin_ids:
            for u in session.scalars(select(User).where(User.id.in_(admin_ids))).all():
                admins[u.id] = u.full_name
        return [
            {
                "id": l.id,
                "admin_name": admins.get(l.admin_user_id, f"Admin #{l.admin_user_id}"),
                "action": l.action,
                "target_type": l.target_type,
                "target_id": l.target_id,
                "details": l.details,
                "created_at": l.created_at,
            }
            for l in logs
        ]
