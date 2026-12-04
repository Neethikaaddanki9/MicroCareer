"""Student and Employer registration page (no public admin signup)."""

from __future__ import annotations

import streamlit as st

from components.navbar import render_public_navbar
from components.theme import navigate_to, render_page_header
from database.initialize import CORE_SKILLS
from services.auth_service import register_employer, register_student

SKILL_OPTIONS = [name for name, _ in CORE_SKILLS]
INTEREST_OPTIONS = [
    "Data Science",
    "Python Automation",
    "Web Development",
    "Artificial Intelligence & ML",
    "UI/UX Design",
    "Business & Excel Analytics",
    "SQL & Databases",
    "Digital Marketing & Content",
]


def render() -> None:
    """Render Student and Employer registration tabs."""
    render_public_navbar()
    render_page_header(
        "Create Your MicroCareer Account",
        "Choose whether you are joining as a college student building experience or an employer/mentor offering scoped projects.",
        badge="Get Started",
    )

    tab_student, tab_employer = st.tabs(["Register as Student", "Register as Employer / Mentor"])

    with tab_student:
        with st.form("student_register_form"):
            c1, c2 = st.columns(2)
            with c1:
                full_name = st.text_input("Full Name *", placeholder="e.g., Ananya Rao")
                email = st.text_input("Email Address *", placeholder="ananya@college.edu")
                password = st.text_input("Password * (min 8 chars, letters + numbers)", type="password")
                confirm_pw = st.text_input("Confirm Password *", type="password")
            with c2:
                college = st.text_input("College / University Name *", placeholder="e.g., ABC Institute of Technology")
                course = st.text_input("Course / Degree *", placeholder="e.g., B.Tech Computer Science")
                academic_year = st.selectbox(
                    "Academic Year *",
                    ["1st Year", "2nd Year", "3rd Year", "4th Year / Final Year", "Postgraduate"],
                )
                skills_sel = st.multiselect("Initial Skills (self-reported)", SKILL_OPTIONS)

            custom_skills = st.text_input(
                "Additional Custom Skills (comma-separated, optional)",
                placeholder="e.g., Power BI, React, Canva",
            )
            interests_sel = st.multiselect("Career Interests", INTEREST_OPTIONS)

            if st.form_submit_button("Create Student Account", type="primary", use_container_width=True):
                all_skills = list(skills_sel) + [s.strip() for s in custom_skills.split(",") if s.strip()]
                res = register_student(
                    full_name=full_name,
                    email=email,
                    password=password,
                    confirm_password=confirm_pw,
                    college=college,
                    course=course,
                    academic_year=academic_year,
                    skills=all_skills,
                    interests=interests_sel,
                )
                if res.success:
                    st.session_state["user_id"] = res.user_id
                    st.session_state["user_role"] = res.role
                    st.session_state["user_name"] = res.full_name
                    st.session_state["user_email"] = res.email
                    st.success("Welcome to MicroCareer! Taking you to your Profile Setup...")
                    navigate_to("student_profile")
                else:
                    st.error(res.message)

    with tab_employer:
        st.info(
            "Employer accounts may require administrator approval before newly posted projects go live to students."
        )
        with st.form("employer_register_form"):
            e1, e2 = st.columns(2)
            with e1:
                emp_name = st.text_input("Your Full Name *", placeholder="e.g., Kiran Desai")
                org_name = st.text_input("Organisation / Company Name *", placeholder="e.g., BrightPath Labs")
                emp_email = st.text_input("Official Email *", placeholder="kiran@brightpath.com")
            with e2:
                org_type = st.selectbox(
                    "Organisation Type *",
                    [
                        "Startup",
                        "Small Business",
                        "Non-Profit / Civic Tech",
                        "Research Lab",
                        "EdTech / Training",
                        "Independent Mentor",
                    ],
                )
                emp_pw = st.text_input("Password * (min 8 chars, letters + numbers)", type="password")
                emp_confirm = st.text_input("Confirm Password *", type="password")

            org_desc = st.text_area(
                "Organisation Description *",
                placeholder="Briefly describe your organisation and the kind of beginner-friendly projects you offer.",
                height=100,
            )

            if st.form_submit_button("Create Employer Account", type="primary", use_container_width=True):
                res = register_employer(
                    employer_name=emp_name,
                    organisation_name=org_name,
                    email=emp_email,
                    password=emp_pw,
                    confirm_password=emp_confirm,
                    organisation_description=org_desc,
                    organisation_type=org_type,
                )
                if res.success:
                    st.session_state["user_id"] = res.user_id
                    st.session_state["user_role"] = res.role
                    st.session_state["user_name"] = res.full_name
                    st.session_state["user_email"] = res.email
                    st.success(res.message)
                    navigate_to("employer_dashboard")
                else:
                    st.error(res.message)

    st.markdown("---")
    if st.button("Already have an account? Sign In"):
        navigate_to("login")
