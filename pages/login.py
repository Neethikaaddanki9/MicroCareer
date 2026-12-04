"""Role-separated login page for Students, Employers, and Administrators."""

from __future__ import annotations

import streamlit as st

from components.navbar import render_public_navbar
from components.theme import navigate_to, render_page_header
from services.auth_service import authenticate_user


def _perform_login(email: str, password: str, role: str, target_page: str) -> None:
    res = authenticate_user(email=email, password=password, expected_role=role)
    if res.success:
        st.session_state["user_id"] = res.user_id
        st.session_state["user_role"] = res.role
        st.session_state["user_name"] = res.full_name
        st.session_state["user_email"] = res.email
        st.success(res.message)
        navigate_to(target_page)
    else:
        st.error(res.message)


def render() -> None:
    """Render the login page with separate tabs for Student, Employer, and Admin."""
    render_public_navbar()

    if st.session_state.get("user_id"):
        role = st.session_state.get("user_role")
        default_page = (
            "student_dashboard"
            if role == "student"
            else ("employer_dashboard" if role == "employer" else "admin_dashboard")
        )
        st.info(f"You are already signed in as {st.session_state.get('user_name')} ({role}).")
        if st.button("Go to My Dashboard", type="primary"):
            navigate_to(default_page)
        return

    render_page_header(
        "Sign In to MicroCareer",
        "Select your account role below to access your dedicated workspace.",
        badge="Secure Authentication",
    )

    tab_student, tab_employer, tab_admin = st.tabs(["Student Login", "Employer Login", "Admin Login"])

    with tab_student:
        with st.form("student_login_form"):
            s_email = st.text_input("Student Email", placeholder="you@college.edu")
            s_pw = st.text_input("Password", type="password")
            if st.form_submit_button("Sign In as Student", type="primary", use_container_width=True):
                _perform_login(s_email, s_pw, "student", "student_dashboard")

    with tab_employer:
        with st.form("employer_login_form"):
            e_email = st.text_input("Official Organisation Email", placeholder="mentor@company.com")
            e_pw = st.text_input("Password", type="password")
            if st.form_submit_button("Sign In as Employer", type="primary", use_container_width=True):
                _perform_login(e_email, e_pw, "employer", "employer_dashboard")

    with tab_admin:
        st.caption("Administrator accounts are provisioned securely via environment configuration—no public admin signup exists.")
        with st.form("admin_login_form"):
            a_email = st.text_input("Admin Email")
            a_pw = st.text_input("Admin Password", type="password")
            if st.form_submit_button("Sign In as Administrator", type="primary", use_container_width=True):
                _perform_login(a_email, a_pw, "admin", "admin_dashboard")

    st.markdown("---")
    c1, c2 = st.columns([2, 1])
    with c1:
        st.caption("New to MicroCareer? Register as a Student or Employer to get started.")
    with c2:
        if st.button("Create an Account", use_container_width=True):
            navigate_to("register")

    with st.expander("Demo Testing Setup Guide (For Judges & Evaluators)", expanded=False):
        st.markdown(
            """
            To explore MicroCareer with pre-populated sample students, demo employers, and 16 projects:
            1. Run the safe demo seeding command locally: `python -m database.seed_data`
            2. Sample student & demo employer accounts created by the seed script use the documented demo password `DemoPass123!` (e.g., `aarav.sharma@student.demo` or `ops@greenleaf.demo`).
            3. Administrator access is configured strictly via environment variables (`MICROCAREER_ADMIN_EMAIL` and `MICROCAREER_ADMIN_PASSWORD`) and never hardcoded in source files.
            """
        )
