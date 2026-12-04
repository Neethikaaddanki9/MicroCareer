"""Career-readiness learning progress analytics service."""

from __future__ import annotations

from collections import Counter
from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from database.connection import db_session
from database.models import Feedback, PortfolioItem, Project, StudentProfile, Submission
from services.project_service import list_open_projects
from services.recommendation_engine import recommend_projects
from services.student_service import calculate_profile_completion, get_student_profile_by_user


def get_career_readiness_summary(user_id: int) -> Dict:
    """Compute real database-backed learning progress metrics and growth recommendations."""
    student = get_student_profile_by_user(user_id)
    if not student:
        return {}

    profile_pct, missing_profile = calculate_profile_completion(student)

    with db_session() as session:
        profile = session.scalar(
            select(StudentProfile)
            .options(
                selectinload(StudentProfile.applications),
                selectinload(StudentProfile.portfolio_items).selectinload(PortfolioItem.project),
                selectinload(StudentProfile.submissions).selectinload(Submission.feedback_list),
            )
            .where(StudentProfile.user_id == user_id)
        )
        assert profile is not None

        completed_items = sorted(profile.portfolio_items, key=lambda x: x.completed_at)
        categories_explored = sorted(
            {item.project.category for item in completed_items if item.project and item.project.category}
        )

        feedback_records: List[Feedback] = []
        for sub in profile.submissions:
            feedback_records.extend(sub.feedback_list)
        feedback_records.sort(key=lambda f: f.created_at)

        feedback_trends = [
            {
                "date": fb.created_at.strftime("%Y-%m-%d"),
                "overall": fb.overall_score,
                "work_quality": fb.work_quality_score,
                "technical_skill": fb.technical_skill_score,
                "communication": fb.communication_score,
                "timeliness": fb.timeliness_score,
            }
            for fb in feedback_records
        ]

        avg_rubric = {}
        weakest_dimension = None
        if feedback_records:
            avg_rubric = {
                "Work Quality": round(sum(f.work_quality_score for f in feedback_records) / len(feedback_records), 2),
                "Technical Skill": round(sum(f.technical_skill_score for f in feedback_records) / len(feedback_records), 2),
                "Communication": round(sum(f.communication_score for f in feedback_records) / len(feedback_records), 2),
                "Timeliness": round(sum(f.timeliness_score for f in feedback_records) / len(feedback_records), 2),
            }
            weakest_dimension = min(avg_rubric, key=avg_rubric.get)

        active_apps = len([a for a in profile.applications if a.status in ("Applied", "Under Review", "Accepted")])
        in_progress_tasks = len(
            [s for s in profile.submissions if s.status in ("Not Started", "In Progress", "Submitted", "Under Review", "Revision Requested")]
        )

    assessed_skills = [s for s in student["skills"] if s["source_type"] == "assessed"]
    self_reported_skills = [s for s in student["skills"] if s["source_type"] == "self_reported"]

    # Recommend next suitable project excluding already applied projects
    applied_ids = set()
    with db_session() as session:
        p = session.scalar(
            select(StudentProfile)
            .options(selectinload(StudentProfile.applications))
            .where(StudentProfile.user_id == user_id)
        )
        if p:
            applied_ids = {a.project_id for a in p.applications}

    open_projects = [proj for proj in list_open_projects() if proj["id"] not in applied_ids]
    recs = recommend_projects(student, open_projects, top_n=5)

    missing_skill_counts = Counter()
    for rec in recs:
        for ms in rec.missing_skills:
            missing_skill_counts[ms] += 1

    skills_to_improve = [s for s, _ in missing_skill_counts.most_common(4)]
    if not skills_to_improve:
        skills_to_improve = [s["name"] for s in self_reported_skills if s["proficiency"] == "Beginner"][:3]

    # Transparent learning indicator score (0-100) based on real progress milestones
    # 30% profile, 35% completed projects (up to 3), 20% assessed skills (up to 4), 15% avg feedback
    proj_component = min(1.0, len(completed_items) / 3.0) * 35.0
    skill_component = min(1.0, len(assessed_skills) / 4.0) * 20.0
    avg_score = (
        sum(t["overall"] for t in feedback_trends) / len(feedback_trends)
        if feedback_trends
        else 0.0
    )
    fb_component = (avg_score / 5.0) * 15.0
    prof_component = (profile_pct / 100.0) * 30.0
    readiness_index = int(round(proj_component + skill_component + fb_component + prof_component))

    learning_recommendations: List[str] = []
    if missing_profile:
        learning_recommendations.append(f"Complete your profile ({', '.join(missing_profile[:2])}) to improve AI match quality.")
    if skills_to_improve:
        learning_recommendations.append(f"Build foundational skill in {', '.join(skills_to_improve[:2])} to unlock higher-fit projects.")
    if weakest_dimension and avg_rubric.get(weakest_dimension, 5.0) < 4.2:
        learning_recommendations.append(f"Focus on {weakest_dimension} (current avg {avg_rubric[weakest_dimension]}/5.0) in your next deliverable.")
    if len(completed_items) < 2:
        learning_recommendations.append("Complete at least 2 real or AI-practice projects to demonstrate consistent execution.")

    return {
        "readiness_index": readiness_index,
        "profile_completion": profile_pct,
        "missing_profile_fields": missing_profile,
        "assessed_skills": assessed_skills,
        "self_reported_skills": self_reported_skills,
        "completed_projects_count": len(completed_items),
        "active_applications_count": active_apps,
        "in_progress_tasks_count": in_progress_tasks,
        "categories_explored": categories_explored,
        "feedback_trends": feedback_trends,
        "avg_rubric": avg_rubric,
        "average_overall_score": round(avg_score, 2) if feedback_trends else None,
        "skills_needing_improvement": skills_to_improve,
        "learning_recommendations": learning_recommendations,
        "next_recommended_project": recs[0] if recs else None,
        "top_recommendations": recs[:3],
    }
