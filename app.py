"""Main Streamlit entry point and RBAC router for MicroCareer."""

from __future__ import annotations

from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

LOGO_PATH = Path(__file__).resolve().parent / "assets" / "logo.png"

st.set_page_config(
    page_title="MicroCareer — Build Experience Before Graduation",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "🎓",
    layout="wide",
    initial_sidebar_state="auto",
)

from components.sidebar import render_sidebar
from components.theme import inject_css, navigate_to
from database.initialize import init_db
from pages import (
    admin_dashboard,
    applications,
    career_tracker,
    employer_dashboard,
    explore_projects,
    landing,
    login,
    manage_projects,
    portfolio,
    practice_projects,
    recommendations,
    register,
    review_applications,
    student_dashboard,
    student_profile,
    submissions,
)
from services.auth_service import check_role_access

ROUTE_PERMISSIONS = {
    "landing": None,
    "explore_projects": None,
    "login": None,
    "register": None,
    "public_portfolio_preview": None,
    "student_dashboard": {"student"},
    "student_profile": {"student"},
    "recommendations": {"student"},
    "practice_projects": {"student"},
    "applications": {"student"},
    "submissions": {"student"},
    "portfolio": {"student"},
    "career_tracker": {"student"},
    "employer_dashboard": {"employer"},
    "manage_projects": {"employer"},
    "review_applications": {"employer"},
    "admin_dashboard": {"admin"},
}

ROUTE_HANDLERS = {
    "landing": landing.render,
    "explore_projects": explore_projects.render,
    "login": login.render,
    "register": register.render,
    "student_dashboard": student_dashboard.render,
    "student_profile": student_profile.render,
    "recommendations": recommendations.render,
    "practice_projects": practice_projects.render,
    "applications": applications.render,
    "submissions": submissions.render,
    "portfolio": portfolio.render,
    "career_tracker": career_tracker.render,
    "employer_dashboard": employer_dashboard.render,
    "manage_projects": manage_projects.render,
    "review_applications": review_applications.render,
    "admin_dashboard": admin_dashboard.render,
}


@st.cache_resource
def _bootstrap_database() -> bool:
    """Initialize database schema, core skills, and env-configured admin once per server process."""
    init_db(seed_demo_if_empty=False)
    return True


def _render_active_view() -> None:
    """Render the active page with RBAC enforcement and query-parameter portfolio support."""
    inject_css()
    _bootstrap_database()

    # Support public shareable portfolio links via ?portfolio=<slug>
    qp_portfolio = st.query_params.get("portfolio")
    if qp_portfolio:
        render_sidebar()
        portfolio.render_public_portfolio(str(qp_portfolio))
        return

    if "current_page" not in st.session_state:
        st.session_state["current_page"] = "landing"

    render_sidebar()

    current_page = st.session_state.get("current_page", "landing")
    if current_page == "public_portfolio_preview":
        slug = st.session_state.get("preview_public_slug", "")
        if st.button("← Back to My Portfolio", key="back_from_preview"):
            navigate_to("portfolio")
        portfolio.render_public_portfolio(slug)
        return

    allowed_roles = ROUTE_PERMISSIONS.get(current_page)
    user_id = st.session_state.get("user_id")
    user_role = st.session_state.get("user_role")

    if allowed_roles is not None:
        if not user_id or not check_role_access(user_role, allowed_roles):
            st.error("Unauthorised access: please sign in with an authorised account for this section.")
            if st.button("Go to Login", type="primary"):
                navigate_to("login")
            return

    handler = ROUTE_HANDLERS.get(current_page, landing.render)
    handler()


# Use hidden st.navigation so Streamlit does not auto-expose unguarded pages/*.py in the sidebar
pg = st.navigation([st.Page(_render_active_view, title="MicroCareer")], position="hidden")
pg.run()
