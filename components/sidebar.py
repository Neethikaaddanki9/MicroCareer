"""Role-based sidebar navigation and in-app notification center."""

from __future__ import annotations

from typing import List, Tuple

import streamlit as st

from components.theme import esc, get_logo_base64, navigate_to
from services.notification_service import (
    get_unread_count,
    get_user_notifications,
    mark_all_read,
    mark_notification_read,
)

STUDENT_NAV: List[Tuple[str, str]] = [
    ("Dashboard", "student_dashboard"),
    ("Profile & Skills", "student_profile"),
    ("Explore Projects", "explore_projects"),
    ("AI Recommendations", "recommendations"),
    ("AI Practice Studio", "practice_projects"),
    ("My Applications", "applications"),
    ("Task Workspace", "submissions"),
    ("My Portfolio", "portfolio"),
    ("Career Tracker", "career_tracker"),
]

EMPLOYER_NAV: List[Tuple[str, str]] = [
    ("Employer Dashboard", "employer_dashboard"),
    ("Manage Projects", "manage_projects"),
    ("Review Applications", "review_applications"),
    ("Browse Catalogue", "explore_projects"),
]

ADMIN_NAV: List[Tuple[str, str]] = [
    ("Admin Dashboard", "admin_dashboard"),
    ("Browse Catalogue", "explore_projects"),
]


def render_sidebar() -> None:
    """Render sidebar navigation tailored to the signed-in user's role or public mode."""
    user_id = st.session_state.get("user_id")
    role = st.session_state.get("user_role")
    full_name = st.session_state.get("user_name", "Guest")
    current_page = st.session_state.get("current_page", "landing")

    with st.sidebar:
        logo_uri = get_logo_base64()
        logo_img = (
            f"<img src='{logo_uri}' style='height:36px; width:36px; border-radius:8px; background:#fff; padding:2px;' alt='Logo'/>"
            if logo_uri
            else ""
        )
        st.markdown(
            f"""
            <div style="display:flex; align-items:center; gap:0.7rem; padding:0.25rem 0 0.75rem 0;">
                {logo_img}
                <div>
                    <div style="font-size:1.1rem; font-weight:800; color:#FFFFFF;">MicroCareer</div>
                    <div style="font-size:0.72rem; color:#93C5FD;">Career-Tech AI Platform</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if not user_id:
            st.markdown(
                "<div style='font-size:0.85rem; color:#CBD5E1; margin-bottom:0.8rem;'>Sign in or create an account to access personalised AI matching, tasks, and portfolios.</div>",
                unsafe_allow_html=True,
            )
            if st.button("Home", use_container_width=True, key="sb_pub_home"):
                navigate_to("landing")
            if st.button("Explore Projects", use_container_width=True, key="sb_pub_explore"):
                navigate_to("explore_projects")
            if st.button("Login", use_container_width=True, key="sb_pub_login"):
                navigate_to("login")
            if st.button("Get Started", use_container_width=True, type="primary", key="sb_pub_reg"):
                navigate_to("register")
            return

        role_label = (role or "user").title()
        st.markdown(
            f"""
            <div style="background:rgba(255,255,255,0.08); border-radius:10px; padding:0.75rem 0.9rem; margin-bottom:0.9rem;">
                <div style="font-size:0.72rem; text-transform:uppercase; letter-spacing:0.05em; color:#93C5FD; font-weight:700;">{esc(role_label)} Account</div>
                <div style="font-size:0.95rem; font-weight:700; color:#FFFFFF; margin-top:0.15rem;">{esc(full_name)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # In-app notifications panel
        unread = get_unread_count(user_id)
        notif_label = f"Notifications ({unread} unread)" if unread > 0 else "Notifications (0)"
        with st.expander(notif_label, expanded=False):
            notifs = get_user_notifications(user_id, limit=8)
            if not notifs:
                st.caption("No notifications yet.")
            else:
                if unread > 0:
                    if st.button("Mark all read", key="sb_mark_all_read", use_container_width=True):
                        mark_all_read(user_id)
                        st.rerun()
                for n in notifs:
                    dot = "🔵 " if not n["is_read"] else ""
                    st.markdown(f"**{dot}{esc(n['title'])}**")
                    st.caption(n["message"])
                    if not n["is_read"]:
                        if st.button("Mark read", key=f"sb_nr_{n['id']}"):
                            mark_notification_read(n["id"], user_id)
                            st.rerun()
                    st.markdown("---")

        nav_items = (
            STUDENT_NAV if role == "student" else (EMPLOYER_NAV if role == "employer" else ADMIN_NAV)
        )
        for label, key in nav_items:
            is_active = current_page == key
            btn_type = "primary" if is_active else "secondary"
            if st.button(label, key=f"sb_nav_{key}", use_container_width=True, type=btn_type):
                navigate_to(key)

        st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)
        if st.button("Public Home", key="sb_go_home", use_container_width=True):
            navigate_to("landing")
        if st.button("Log Out", key="sb_logout", use_container_width=True):
            for k in ["user_id", "user_role", "user_name", "user_email"]:
                st.session_state.pop(k, None)
            st.session_state["current_page"] = "landing"
            st.rerun()
