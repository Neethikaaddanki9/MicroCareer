"""Tests for the AI recommendation engine and practice project generator."""

from __future__ import annotations

from services.auth_service import register_student
from services.practice_generator import generate_practice_brief, save_and_start_practice_project
from services.recommendation_engine import recommend_projects
from services.student_service import get_student_profile_by_user
from services.submission_service import get_student_tasks


def test_recommendation_engine_deterministic_and_accurate():
    student = {
        "skills": [
            {"name": "Python", "proficiency": "Intermediate", "source_type": "self_reported"},
            {"name": "Pandas", "proficiency": "Intermediate", "source_type": "assessed"},
            {"name": "Excel", "proficiency": "Beginner", "source_type": "self_reported"},
        ],
        "interests": ["Data Science", "Analytics"],
        "preferred_categories": ["Data Science & Analytics"],
        "weekly_availability_hours": 10,
        "course": "B.Tech Data Science",
        "about_me": "Interested in Python and Pandas analytics.",
    }
    projects = [
        {
            "id": 1,
            "title": "Student Performance Data Analysis",
            "description": "Analyse student marks with Python, Pandas, and Data Visualisation.",
            "category": "Data Science & Analytics",
            "difficulty": "Intermediate",
            "skill_names": ["Python", "Pandas", "Data Visualisation"],
        },
        {
            "id": 2,
            "title": "Mobile UI Wireframe Kit",
            "description": "Design mobile UI screens in Figma.",
            "category": "UI/UX & Graphic Design",
            "difficulty": "Beginner",
            "skill_names": ["UI/UX", "Figma"],
        },
    ]

    recs_run1 = recommend_projects(student, projects)
    recs_run2 = recommend_projects(student, projects)

    # Deterministic (not random)
    assert [r.match_percentage for r in recs_run1] == [r.match_percentage for r in recs_run2]
    assert recs_run1[0].project["id"] == 1
    assert recs_run1[0].match_percentage > recs_run1[1].match_percentage
    assert set(recs_run1[0].matched_skills) == {"Python", "Pandas"}
    assert recs_run1[0].missing_skills == ["Data Visualisation"]
    assert recs_run1[0].suggested_next_skill == "Data Visualisation"


def test_recommendation_handles_empty_data():
    empty_student = {
        "skills": [],
        "interests": [],
        "preferred_categories": [],
        "weekly_availability_hours": 5,
    }
    assert recommend_projects(empty_student, []) == []

    recs = recommend_projects(
        empty_student,
        [
            {
                "id": 10,
                "title": "Python Beginner Task",
                "description": "Simple marks calculator.",
                "category": "Software & Web Development",
                "difficulty": "Beginner",
                "skill_names": ["Python"],
            }
        ],
    )
    assert len(recs) == 1
    assert 5 <= recs[0].match_percentage <= 99
    assert recs[0].missing_skills == ["Python"]


def test_practice_generator_and_workspace_enrollment():
    res = register_student(
        full_name="Practice Learner",
        email="practice@college.edu",
        password="Password123",
        confirm_password="Password123",
        college="Tech College",
        course="B.Tech",
        academic_year="1st Year",
        skills=["Python"],
        interests=["Python Automation"],
    )
    assert res.success is True

    brief = generate_practice_brief("Python", "Beginner", "1 Week", "Software & Web Development")
    assert brief["project_type"] == "AI-Practice"
    assert brief["payment_status"] == "Practice Only"
    assert "Problem Statement" not in brief["title"]
    assert brief["deliverables"]
    assert brief["evaluation_criteria"]

    ok, _, proj_id = save_and_start_practice_project(res.user_id, brief)
    assert ok is True
    assert proj_id > 0

    tasks = get_student_tasks(res.user_id)
    assert len(tasks) == 1
    assert tasks[0]["project_id"] == proj_id
    assert tasks[0]["status"] == "In Progress"

    student = get_student_profile_by_user(res.user_id)
    assert student is not None
