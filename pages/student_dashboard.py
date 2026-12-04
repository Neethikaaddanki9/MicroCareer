"""Student Dashboard displaying real database-backed metrics, charts, and recommendations."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from components.dashboard_cards import render_metric_card
from components.project_card import render_project_card
from components.theme import esc, navigate_to, render_empty_state, render_page_header, status_badge_html
from services.application_service import get_student_applications
from services.career_service import get_career_readiness_summary
from services.portfolio_service import get_student_portfolio_by_user
from services.project_service import get_student_bookmarks, list_open_projects
from services.recommendation_engine import recommend_projects
from services.student_service import calculate_profile_completion, get_student_profile_by_user
from services.submission_service import get_student_tasks


def render() -> None:
    """Render the protected Student Dashboard."""
    user_id = st.session_state.get("user_id")
    if st.session_state.get("user_role") != "student" or not user_id:
        st.error("Access denied. Please sign in with a student account.")
        return

    student = get_student_profile_by_user(user_id)
    if not student:
        st.error("Student profile record could not be loaded.")
        return

    apps = get_student_applications(user_id)
    tasks = get_student_tasks(user_id)
    portfolio = get_student_portfolio_by_user(user_id)
    career = get_career_readiness_summary(user_id)
    open_projects = list_open_projects()
    applied_ids = {a["project_id"] for a in apps}
    candidate_projects = [p for p in open_projects if p["id"] not in applied_ids]
    recs = recommend_projects(student, candidate_projects, top_n=3)
    bookmarks = set(get_student_bookmarks(user_id))
    profile_pct, _ = calculate_profile_completion(student)

    completed_count = len(portfolio["items"]) if portfolio else 0
    in_progress_count = len([t for t in tasks if t["status"] != "Approved"])
    assessed_skills = [s for s in student["skills"] if s["source_type"] == "assessed"]
    high_matches = len([r for r in recs if r.match_percentage >= 50])

    render_page_header(
        f"Welcome back, {student['full_name']}",
        f"{student['course']} • {student['college']} ({student['academic_year']})",
        badge="Student Dashboard",
    )

    # 6 Core Dashboard Cards
    c1, c2, c3 = st.columns(3)
    with c1:
        render_metric_card("Recommended Projects", len(recs), f"{high_matches} strong skill fits available", "#2563EB")
    with c2:
        render_metric_card("Applications Sent", len(apps), f"{len([a for a in apps if a['status'] == 'Accepted'])} accepted", "#14213D")
    with c3:
        render_metric_card("Tasks in Progress", in_progress_count, "Active project workspaces", "#D97706")

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

    c4, c5, c6 = st.columns(3)
    with c4:
        render_metric_card("Completed Projects", completed_count, "Approved portfolio deliverables", "#16A34A")
    with c5:
        render_metric_card(
            "Skills Demonstrated",
            len(assessed_skills),
            f"{len(student['skills'])} total ({len(assessed_skills)} assessed)",
            "#2563EB",
        )
    with c6:
        portfolio_pct = min(100, completed_count * 34) if completed_count < 3 else 100
        render_metric_card("Portfolio Progress", f"{portfolio_pct}%", "Target: 3 completed projects", "#16A34A")

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)

    # Progress Indicators & Skills Overview
    col_left, col_right = st.columns([1.2, 1.0])
    with col_left:
        st.markdown("#### Learning & Readiness Progress")
        st.caption(f"Profile Completion: {profile_pct}%")
        st.progress(profile_pct / 100.0)
        readiness_idx = career.get("readiness_index", 0)
        st.caption(f"Career-Readiness Learning Indicator: {readiness_idx}/100 (learning progress only)")
        st.progress(readiness_idx / 100.0)

        st.markdown("#### Your Skills Overview")
        if not student["skills"]:
            st.info("You haven't added skills yet. Add skills in your profile to power AI project matching.")
            if st.button("Add Skills Now", type="primary", key="sd_add_skills"):
                navigate_to("student_profile")
        else:
            badges_html = ""
            for sk in student["skills"]:
                cls = "mc-badge-green" if sk["source_type"] == "assessed" else "mc-badge-slate"
                tag = "Assessed ✓" if sk["source_type"] == "assessed" else "Self-Reported"
                badges_html += f"<span class='mc-badge {cls}'>{esc(sk['name'])} ({esc(sk['proficiency'])} • {tag})</span>"
            st.markdown(badges_html, unsafe_allow_html=True)

    with col_right:
        st.markdown("#### Activity & Skill Distribution")
        if student["skills"]:
            df_sk = pd.DataFrame(student["skills"])
            counts = df_sk.groupby(["proficiency", "source_type"]).size().reset_index(name="Count")
            fig = px.bar(
                counts,
                x="proficiency",
                y="Count",
                color="source_type",
                barmode="stack",
                color_discrete_map={"assessed": "#16A34A", "self_reported": "#2563EB"},
                title="Skills by Proficiency & Verification",
            )
            fig.update_layout(height=270, margin=dict(l=10, r=10, t=40, b=10), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.caption("Add skills to visualise your proficiency distribution.")

    st.markdown("<div class='mc-divider'></div>", unsafe_allow_html=True)

    # Top AI-Recommended Projects
    r_head, r_btn = st.columns([3, 1])
    with r_head:
        st.markdown("### Top AI-Recommended Projects")
    with r_btn:
        if st.button("View All Matches →", use_container_width=True, key="sd_all_recs"):
            navigate_to("recommendations")

    if not recs:
        render_empty_state(
            "No new open projects to recommend right now",
            "Try generating an AI Practice Project tailored to your skills so you can keep building your portfolio.",
            cta_label="Open AI Practice Studio",
            cta_page="practice_projects",
        )
    else:
        for rec in recs:
            render_project_card(
                rec.project,
                user_id=user_id,
                user_role="student",
                bookmarked_ids=bookmarks,
                recommendation=rec,
                key_prefix="sd_rec",
            )

    st.markdown("<div class='mc-divider'></div>", unsafe_allow_html=True)

    # Active Applications & Tasks Summary
    a_col, t_col = st.columns(2)
    with a_col:
        st.markdown("### Recent Applications")
        if not apps:
            st.caption("No applications submitted yet. Browse the Project Catalogue to apply.")
        else:
            for a in apps[:4]:
                st.markdown(
                    f"<div class='mc-card' style='padding:0.9rem 1rem;'>"
                    f"<strong>{esc(a['project_title'])}</strong><br/>"
                    f"<span style='font-size:0.82rem; color:#64748B;'>{esc(a['provider_name'])}</span> &nbsp; "
                    f"{status_badge_html(a['status'])}</div>",
                    unsafe_allow_html=True,
                )
            if st.button("Manage Applications", key="sd_go_apps"):
                navigate_to("applications")

    with t_col:
        st.markdown("### Active Task Workspaces")
        active_tasks = [t for t in tasks if t["status"] != "Approved"]
        if not active_tasks:
            st.caption("No active tasks right now. Accepted or practice projects will appear here.")
        else:
            for t in active_tasks[:4]:
                st.markdown(
                    f"<div class='mc-card' style='padding:0.9rem 1rem;'>"
                    f"<strong>{esc(t['project_title'])}</strong><br/>"
                    f"<span style='font-size:0.82rem; color:#64748B;'>Deadline: {esc(t['deadline'] or 'Flexible')}</span> &nbsp; "
                    f"{status_badge_html(t['status'])}</div>",
                    unsafe_allow_html=True,
                )
            if st.button("Open Task Workspace", key="sd_go_tasks", type="primary"):
                navigate_to("submissions")
