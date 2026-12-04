"""Employer Dashboard with organisation profile management and real DB metrics."""

from __future__ import annotations

import streamlit as st

from components.dashboard_cards import render_metric_card
from components.theme import esc, navigate_to, render_page_header, status_badge_html
from services.application_service import get_employer_applications
from services.project_service import (
    get_employer_profile_by_user,
    get_employer_projects,
    update_employer_profile,
)
from services.submission_service import get_employer_submissions


def render() -> None:
    """Render the protected Employer Dashboard."""
    user_id = st.session_state.get("user_id")
    if st.session_state.get("user_role") != "employer" or not user_id:
        st.error("Access denied. Employer account required.")
        return

    emp = get_employer_profile_by_user(user_id)
    if not emp:
        st.error("Employer profile not found.")
        return

    projects = get_employer_projects(user_id)
    apps = get_employer_applications(user_id)
    subs = get_employer_submissions(user_id)

    open_count = len([p for p in projects if p["status"] == "open"])
    pending_apps = len([a for a in apps if a["status"] in ("Applied", "Under Review")])
    review_subs = len([s for s in subs if s["status"] in ("Submitted", "Under Review")])

    render_page_header(
        f"Employer Workspace — {emp['organisation_name']}",
        f"Signed in as {emp['full_name']} ({emp['organisation_type']})",
        badge=f"Account Status: {emp['approval_status'].title()}",
    )

    if emp["approval_status"] == "pending":
        st.warning(
            "Your employer account is currently **pending administrator approval**. "
            "You can update your organisation profile and save project drafts, which can be published once approved."
        )
    elif emp["approval_status"] == "rejected":
        st.error("Your employer account approval was rejected. Please contact the platform administrator.")

    if emp.get("is_demo"):
        st.info("This is a clearly labelled **Sample Demo Employer** account for platform demonstration.")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_metric_card("Total Projects", len(projects), f"{open_count} currently open", "#2563EB")
    with c2:
        render_metric_card("Applications Received", len(apps), f"{pending_apps} awaiting decision", "#14213D")
    with c3:
        render_metric_card("Submissions to Review", review_subs, f"{len(subs)} total workspaces", "#D97706")
    with c4:
        approved_subs = len([s for s in subs if s["status"] == "Approved"])
        render_metric_card("Approved Deliverables", approved_subs, "Completed student outcomes", "#16A34A")

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)

    q1, q2, _ = st.columns([1.2, 1.3, 2])
    with q1:
        if st.button("Post / Manage Projects", type="primary", use_container_width=True):
            navigate_to("manage_projects")
    with q2:
        if st.button("Review Applications & Work", type="secondary", use_container_width=True):
            navigate_to("review_applications")

    st.markdown("<div class='mc-divider'></div>", unsafe_allow_html=True)
    st.markdown("### Organisation Profile")

    with st.form("employer_org_profile_form"):
        e1, e2 = st.columns(2)
        with e1:
            full_name = st.text_input("Contact Name *", value=emp["full_name"])
            org_name = st.text_input("Organisation Name *", value=emp["organisation_name"])
            org_type = st.selectbox(
                "Organisation Type",
                [
                    "Startup",
                    "Small Business",
                    "Small Business / E-Commerce",
                    "Research & Civic Tech Lab",
                    "EdTech Startup",
                    "Non-Profit / Civic Tech",
                    "Independent Mentor",
                ],
                index=0,
            )
        with e2:
            website_url = st.text_input("Website URL (optional)", value=emp.get("website_url", ""), placeholder="https://...")
            location = st.text_input("Location", value=emp.get("location", ""), placeholder="e.g., Bengaluru (Remote)")
            st.markdown(f"**Approval Status:** {status_badge_html(emp['approval_status'])}", unsafe_allow_html=True)

        org_desc = st.text_area("Organisation Description *", value=emp.get("organisation_description", ""), height=100)

        if st.form_submit_button("Save Organisation Profile", type="primary"):
            ok, msg = update_employer_profile(
                user_id=user_id,
                full_name=full_name,
                organisation_name=org_name,
                organisation_type=org_type,
                organisation_description=org_desc,
                website_url=website_url,
                location=location,
            )
            if ok:
                st.session_state["user_name"] = full_name.strip()
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)
