"""Student My Applications management page."""

from __future__ import annotations

import streamlit as st

from components.theme import esc, navigate_to, render_empty_state, render_page_header, status_badge_html
from services.application_service import get_student_applications, withdraw_application


def render() -> None:
    """Render the student's application history and withdrawal controls."""
    user_id = st.session_state.get("user_id")
    if st.session_state.get("user_role") != "student" or not user_id:
        st.error("Access denied. Student account required.")
        return

    render_page_header(
        "My Applications",
        "Track your project applications, statuses, and jump into accepted task workspaces.",
        badge="Application Tracker",
    )

    apps = get_student_applications(user_id)
    if not apps:
        render_empty_state(
            "You haven't applied to any projects yet",
            "Browse the Project Catalogue or check AI Recommendations to submit your first application.",
            cta_label="Explore Projects",
            cta_page="explore_projects",
        )
        return

    status_filter = st.selectbox(
        "Filter by Status",
        ["All", "Applied", "Under Review", "Accepted", "Rejected", "Withdrawn"],
    )
    filtered = [a for a in apps if status_filter == "All" or a["status"] == status_filter]

    if not filtered:
        st.info(f"No applications with status '{status_filter}'.")
        return

    for app in filtered:
        applied_str = app["applied_at"].strftime("%Y-%m-%d %H:%M") if app["applied_at"] else ""
        st.markdown(
            f"""
            <div class="mc-card">
                <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:0.5rem;">
                    <div>
                        <span style="font-size:1.1rem; font-weight:800; color:#14213D;">{esc(app['project_title'])}</span>
                    </div>
                    <div>{status_badge_html(app['status'])} {status_badge_html(app['project_type'])}</div>
                </div>
                <div style="font-size:0.84rem; color:#64748B; margin:0.35rem 0 0.6rem 0;">
                    Provider: {esc(app['provider_name'])} &nbsp;|&nbsp;
                    Category: {esc(app['category'])} &nbsp;|&nbsp;
                    Difficulty: {esc(app['difficulty'])} &nbsp;|&nbsp;
                    Applied: {esc(applied_str)}
                </div>
                <div style="font-size:0.9rem; color:#334155;">
                    <strong>Application Message:</strong> {esc(app['message'])}<br/>
                    <strong>Relevant Skills:</strong> {esc(app['relevant_skills'] or 'Not specified')}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        c1, c2, _ = st.columns([1.2, 1.2, 2.5])
        with c1:
            if app["status"] == "Accepted":
                if st.button("Open Task Workspace", key=f"app_ws_{app['id']}", type="primary", use_container_width=True):
                    navigate_to("submissions")
        with c2:
            if app["status"] in ("Applied", "Under Review"):
                if st.button("Withdraw Application", key=f"app_wd_{app['id']}", use_container_width=True):
                    ok, msg = withdraw_application(user_id, app["id"])
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
