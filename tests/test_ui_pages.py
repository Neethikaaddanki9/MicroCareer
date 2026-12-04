"""Streamlit AppTest integration suite verifying every page renders cleanly without exceptions."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from database.seed_data import seed_demo_data
from services.auth_service import authenticate_user, create_admin_account

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def test_public_and_protected_pages_render_without_exceptions():
    seed_demo_data(only_if_empty=False)
    adm = create_admin_account("uiadmin@microcareer.local", "AdminPass123!")
    assert adm.success is True

    stu_auth = authenticate_user("aarav.sharma@student.demo", "DemoPass123!", expected_role="student")
    emp_auth = authenticate_user("ops@greenleaf.demo", "DemoPass123!", expected_role="employer")
    assert stu_auth.success and emp_auth.success

    # 1. Public pages
    for page in ["landing", "explore_projects", "login", "register"]:
        at = AppTest.from_file(APP_PATH, default_timeout=20)
        at.session_state["current_page"] = page
        at.run()
        assert not at.exception, f"Exception on public page {page}: {at.exception}"

    # 2. Public shareable portfolio route via query parameter
    at_pub_port = AppTest.from_file(APP_PATH, default_timeout=20)
    at_pub_port.query_params["portfolio"] = "aarav-sharma-demo"
    at_pub_port.run()
    assert not at_pub_port.exception, f"Exception on public portfolio query route: {at_pub_port.exception}"

    # 3. Unauthorised access check (guest trying to view protected dashboards)
    for blocked_page in ["student_dashboard", "employer_dashboard", "admin_dashboard"]:
        at = AppTest.from_file(APP_PATH, default_timeout=20)
        at.session_state["current_page"] = blocked_page
        at.run()
        assert not at.exception
        assert len(at.error) >= 1

    # 4. Student pages
    student_pages = [
        "student_dashboard",
        "student_profile",
        "explore_projects",
        "recommendations",
        "practice_projects",
        "applications",
        "submissions",
        "portfolio",
        "career_tracker",
    ]
    for page in student_pages:
        at = AppTest.from_file(APP_PATH, default_timeout=20)
        at.session_state["user_id"] = stu_auth.user_id
        at.session_state["user_role"] = "student"
        at.session_state["user_name"] = stu_auth.full_name
        at.session_state["user_email"] = stu_auth.email
        at.session_state["current_page"] = page
        at.run()
        assert not at.exception, f"Exception on student page {page}: {at.exception}"

    # 5. Employer pages
    for page in ["employer_dashboard", "manage_projects", "review_applications"]:
        at = AppTest.from_file(APP_PATH, default_timeout=20)
        at.session_state["user_id"] = emp_auth.user_id
        at.session_state["user_role"] = "employer"
        at.session_state["user_name"] = emp_auth.full_name
        at.session_state["user_email"] = emp_auth.email
        at.session_state["current_page"] = page
        at.run()
        assert not at.exception, f"Exception on employer page {page}: {at.exception}"

    # 6. Admin page
    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.session_state["user_id"] = adm.user_id
    at.session_state["user_role"] = "admin"
    at.session_state["user_name"] = adm.full_name
    at.session_state["user_email"] = adm.email
    at.session_state["current_page"] = "admin_dashboard"
    at.run()
    assert not at.exception, f"Exception on admin_dashboard: {at.exception}"
