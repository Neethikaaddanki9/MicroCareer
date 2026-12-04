"""Relational SQLAlchemy models for MicroCareer."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.connection import Base


def utcnow() -> datetime:
    """Return current naive UTC datetime for consistent SQLite/PostgreSQL storage."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # student | employer | admin
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    student_profile: Mapped[Optional["StudentProfile"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    employer_profile: Mapped[Optional["EmployerProfile"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    notifications: Mapped[List["Notification"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("role IN ('student', 'employer', 'admin')", name="ck_users_role"),
    )


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    college: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    course: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    academic_year: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    about_me: Mapped[str] = mapped_column(Text, default="", nullable=False)
    interests: Mapped[str] = mapped_column(Text, default="", nullable=False)  # Comma-separated
    preferred_categories: Mapped[str] = mapped_column(Text, default="", nullable=False)  # Comma-separated
    weekly_availability_hours: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    github_url: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    portfolio_url: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    profile_photo_path: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    portfolio_public: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    portfolio_slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="student_profile")
    skills: Mapped[List["StudentSkill"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )
    applications: Mapped[List["Application"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )
    submissions: Mapped[List["Submission"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )
    bookmarks: Mapped[List["Bookmark"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )
    portfolio_items: Mapped[List["PortfolioItem"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )


class EmployerProfile(Base):
    __tablename__ = "employer_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    organisation_name: Mapped[str] = mapped_column(String(200), nullable=False)
    organisation_type: Mapped[str] = mapped_column(String(100), nullable=False)
    organisation_description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    website_url: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    location: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    approval_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="employer_profile")
    projects: Mapped[List["Project"]] = relationship(
        back_populates="employer", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(
            "approval_status IN ('pending', 'approved', 'rejected')",
            name="ck_employer_approval_status",
        ),
    )


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(100), default="General", nullable=False)
    is_custom: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class StudentSkill(Base):
    __tablename__ = "student_skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    proficiency: Mapped[str] = mapped_column(String(32), default="Beginner", nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), default="self_reported", nullable=False)  # self_reported | assessed
    verified_project_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    student: Mapped["StudentProfile"] = relationship(back_populates="skills")
    skill: Mapped["Skill"] = relationship()

    __table_args__ = (
        UniqueConstraint("student_id", "skill_id", name="uq_student_skill"),
        CheckConstraint("proficiency IN ('Beginner', 'Intermediate', 'Advanced')", name="ck_student_skill_proficiency"),
        CheckConstraint("source_type IN ('self_reported', 'assessed')", name="ck_student_skill_source"),
    )


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employer_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("employer_profiles.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    problem_statement: Mapped[str] = mapped_column(Text, default="", nullable=False)
    objectives: Mapped[str] = mapped_column(Text, default="", nullable=False)
    instructions: Mapped[str] = mapped_column(Text, default="", nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    difficulty: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # Beginner | Intermediate | Advanced
    estimated_duration: Mapped[str] = mapped_column(String(64), nullable=False)
    duration_weeks: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    deadline: Mapped[str] = mapped_column(String(32), default="", nullable=False)
    positions_available: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    payment_status: Mapped[str] = mapped_column(String(32), default="Volunteer", nullable=False)  # Paid | Volunteer | Practice Only
    project_type: Mapped[str] = mapped_column(String(32), default="Real-Business", nullable=False, index=True)  # Real-Business | AI-Practice
    requirements: Mapped[str] = mapped_column(Text, default="", nullable=False)
    deliverables: Mapped[str] = mapped_column(Text, default="", nullable=False)
    evaluation_criteria: Mapped[str] = mapped_column(Text, default="", nullable=False)
    provider_label: Mapped[str] = mapped_column(String(200), default="MicroCareer AI Practice Studio", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="open", nullable=False, index=True)
    # status: draft | pending_approval | open | closed | rejected
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_reported: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    report_reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    employer: Mapped[Optional["EmployerProfile"]] = relationship(back_populates="projects")
    project_skills: Mapped[List["ProjectSkill"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    applications: Mapped[List["Application"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    submissions: Mapped[List["Submission"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("difficulty IN ('Beginner', 'Intermediate', 'Advanced')", name="ck_project_difficulty"),
        CheckConstraint("payment_status IN ('Paid', 'Volunteer', 'Practice Only')", name="ck_project_payment"),
        CheckConstraint("project_type IN ('Real-Business', 'AI-Practice')", name="ck_project_type"),
        CheckConstraint(
            "status IN ('draft', 'pending_approval', 'open', 'closed', 'rejected')",
            name="ck_project_status",
        ),
    )


class ProjectSkill(Base):
    __tablename__ = "project_skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    required_proficiency: Mapped[str] = mapped_column(String(32), default="Beginner", nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    project: Mapped["Project"] = relationship(back_populates="project_skills")
    skill: Mapped["Skill"] = relationship()

    __table_args__ = (
        UniqueConstraint("project_id", "skill_id", name="uq_project_skill"),
    )


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    relevant_skills: Mapped[str] = mapped_column(Text, default="", nullable=False)
    portfolio_link: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="Applied", nullable=False, index=True)
    applied_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    student: Mapped["StudentProfile"] = relationship(back_populates="applications")
    project: Mapped["Project"] = relationship(back_populates="applications")
    submission: Mapped[Optional["Submission"]] = relationship(
        back_populates="application", uselist=False, cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("student_id", "project_id", name="uq_application_student_project"),
        CheckConstraint(
            "status IN ('Applied', 'Under Review', 'Accepted', 'Rejected', 'Withdrawn')",
            name="ck_application_status",
        ),
    )


class Submission(Base):
    __tablename__ = "submissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    student_id: Mapped[int] = mapped_column(ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    written_explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    github_url: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    demo_url: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    attachment_path: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    attachment_name: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="Not Started", nullable=False, index=True)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    application: Mapped["Application"] = relationship(back_populates="submission")
    student: Mapped["StudentProfile"] = relationship(back_populates="submissions")
    project: Mapped["Project"] = relationship(back_populates="submissions")
    feedback_list: Mapped[List["Feedback"]] = relationship(
        back_populates="submission", cascade="all, delete-orphan"
    )
    portfolio_item: Mapped[Optional["PortfolioItem"]] = relationship(
        back_populates="submission", uselist=False, cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('Not Started', 'In Progress', 'Submitted', 'Under Review', 'Revision Requested', 'Approved')",
            name="ck_submission_status",
        ),
    )


class Feedback(Base):
    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    submission_id: Mapped[int] = mapped_column(ForeignKey("submissions.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    work_quality_score: Mapped[int] = mapped_column(Integer, nullable=False)
    technical_skill_score: Mapped[int] = mapped_column(Integer, nullable=False)
    communication_score: Mapped[int] = mapped_column(Integer, nullable=False)
    timeliness_score: Mapped[int] = mapped_column(Integer, nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    written_feedback: Mapped[str] = mapped_column(Text, nullable=False)
    improvement_suggestions: Mapped[str] = mapped_column(Text, default="", nullable=False)
    assessed_skills: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    submission: Mapped["Submission"] = relationship(back_populates="feedback_list")

    __table_args__ = (
        CheckConstraint("work_quality_score BETWEEN 1 AND 5", name="ck_fb_quality"),
        CheckConstraint("technical_skill_score BETWEEN 1 AND 5", name="ck_fb_tech"),
        CheckConstraint("communication_score BETWEEN 1 AND 5", name="ck_fb_comm"),
        CheckConstraint("timeliness_score BETWEEN 1 AND 5", name="ck_fb_time"),
    )


class Bookmark(Base):
    __tablename__ = "bookmarks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    student: Mapped["StudentProfile"] = relationship(back_populates="bookmarks")
    project: Mapped["Project"] = relationship()

    __table_args__ = (
        UniqueConstraint("student_id", "project_id", name="uq_bookmark_student_project"),
    )


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    notification_type: Mapped[str] = mapped_column(String(50), default="info", nullable=False)
    link_page: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="notifications")


class PortfolioItem(Base):
    __tablename__ = "portfolio_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    submission_id: Mapped[int] = mapped_column(ForeignKey("submissions.id", ondelete="CASCADE"), unique=True, nullable=False)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    skills_demonstrated: Mapped[str] = mapped_column(Text, default="", nullable=False)
    github_url: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    demo_url: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    feedback_excerpt: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    student: Mapped["StudentProfile"] = relationship(back_populates="portfolio_items")
    submission: Mapped["Submission"] = relationship(back_populates="portfolio_item")
    project: Mapped["Project"] = relationship()


class AdminAuditLog(Base):
    __tablename__ = "admin_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    admin_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    target_type: Mapped[str] = mapped_column(String(64), nullable=False)
    target_id: Mapped[int] = mapped_column(Integer, nullable=False)
    details: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    __table_args__ = (
        Index("ix_audit_target", "target_type", "target_id"),
    )
