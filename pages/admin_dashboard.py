"""Protected Platform Administrator Dashboard with moderation, mentor review, and audit logs."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.dashboard_cards import render_metric_card
from components.theme import esc, render_page_header, status_badge_html
from services.admin_service import (
    get_audit_logs,
    get_platform_stats,
    list_all_employers,
    list_all_projects_admin,
    list_all_users_admin,
    list_recent_applications_admin,
    moderate_project,
    set_employer_approval,
    toggle_user_active,
)
from services.feedback_service import get_practice_submissions_for_mentor, submit_evaluation_feedback


def render() -> None:
    """Render the protected Administrator Dashboard."""
    user_id = st.session_state.get("user_id")
    if st.session_state.get("user_role") != "admin" or not user_id:
        st.error("Unauthorised: Administrator access required.")
        return

    render_page_header(
        "Platform Administration & Governance",
        "Approve employer accounts, moderate project listings, review reported content, and inspect audit logs.",
        badge="Protected Admin Panel",
    )

    stats = get_platform_stats(user_id)
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_metric_card("Students", stats["total_students"], "Registered learners", "#2563EB")
    with k2:
        render_metric_card("Employers", stats["total_employers"], f"{stats['pending_employers']} pending approval", "#14213D")
    with k3:
        render_metric_card("Projects", stats["total_projects"], f"{stats['open_projects']} open • {stats['pending_projects']} pending", "#16A34A")
    with k4:
        render_metric_card("Reported Listings", stats["reported_projects"], "Moderation queue", "#DC2626")
    with k5:
        render_metric_card("Applications", stats["total_applications"], f"{stats['approved_submissions']} approved tasks", "#D97706")

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)

    tab_emp, tab_proj, tab_mentor, tab_users, tab_audit = st.tabs(
        [
            "Employer Approvals",
            "Projects & Reports",
            "Practice Mentor Queue",
            "Users & Applications",
            "Audit Logs",
        ]
    )

    with tab_emp:
        employers = list_all_employers(user_id)
        if not employers:
            st.info("No employer accounts registered yet.")
        else:
            for e in employers:
                st.markdown(
                    f"""
                    <div class="mc-card">
                        <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:0.5rem;">
                            <div>
                                <strong style="font-size:1.05rem; color:#14213D;">{esc(e['organisation_name'])}</strong>
                                <span style="color:#64748B;"> ({esc(e['organisation_type'])})</span>
                            </div>
                            <div>{status_badge_html(e['approval_status'])}</div>
                        </div>
                        <div style="font-size:0.85rem; color:#475569; margin:0.35rem 0;">
                            Contact: {esc(e['full_name'])} &lt;{esc(e['email'])}&gt; &nbsp;|&nbsp; Projects: {e['project_count']}<br/>
                            {esc(e['description'])}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                b1, b2, _ = st.columns([1, 1, 3])
                with b1:
                    if e["approval_status"] != "approved":
                        if st.button("Approve", key=f"adm_emp_app_{e['employer_id']}", type="primary", use_container_width=True):
                            ok, msg = set_employer_approval(user_id, e["employer_id"], "approved")
                            if ok:
                                st.success(msg)
                                st.rerun()
                with b2:
                    if e["approval_status"] != "rejected":
                        if st.button("Reject", key=f"adm_emp_rej_{e['employer_id']}", use_container_width=True):
                            ok, msg = set_employer_approval(user_id, e["employer_id"], "rejected")
                            if ok:
                                st.warning(msg)
                                st.rerun()

    with tab_proj:
        projects = list_all_projects_admin(user_id)
        filter_mode = st.selectbox(
            "Filter Listings",
            ["All", "Pending Approval", "Reported Only", "Open", "Closed", "Rejected"],
        )
        filtered = []
        for p in projects:
            if filter_mode == "Pending Approval" and p["status"] != "pending_approval":
                continue
            if filter_mode == "Reported Only" and not p["is_reported"]:
                continue
            if filter_mode in ("Open", "Closed", "Rejected") and p["status"] != filter_mode.lower():
                continue
            filtered.append(p)

        if not filtered:
            st.info("No projects match this moderation filter.")
        else:
            for p in filtered:
                rep_badge = "<span class='mc-badge mc-badge-red'>REPORTED</span>" if p["is_reported"] else ""
                st.markdown(
                    f"""
                    <div class="mc-card">
                        <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:0.5rem;">
                            <div style="font-weight:800; color:#14213D;">{esc(p['title'])}</div>
                            <div>{rep_badge} {status_badge_html(p['status'])} {status_badge_html(p['project_type'])}</div>
                        </div>
                        <div style="font-size:0.84rem; color:#64748B; margin:0.25rem 0;">
                            Provider: {esc(p['provider'])} &nbsp;|&nbsp; Category: {esc(p['category'])} &nbsp;|&nbsp;
                            Applications: {p['applications_count']}
                        </div>
                        {"<div style='color:#B91C1C; font-size:0.85rem;'><strong>Report Reason:</strong> " + esc(p['report_reason']) + "</div>" if p['is_reported'] else ""}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                c1, c2, c3, c4 = st.columns([1, 1, 1, 1.5])
                with c1:
                    if p["status"] != "open":
                        if st.button("Approve / Open", key=f"adm_p_open_{p['id']}", type="primary", use_container_width=True):
                            ok, msg = moderate_project(user_id, p["id"], "open")
                            if ok:
                                st.success(msg)
                                st.rerun()
                with c2:
                    if p["status"] != "rejected":
                        if st.button("Reject", key=f"adm_p_rej_{p['id']}", use_container_width=True):
                            ok, msg = moderate_project(user_id, p["id"], "rejected")
                            if ok:
                                st.warning(msg)
                                st.rerun()
                with c3:
                    if p["status"] == "open":
                        if st.button("Close", key=f"adm_p_cls_{p['id']}", use_container_width=True):
                            ok, msg = moderate_project(user_id, p["id"], "closed")
                            if ok:
                                st.info(msg)
                                st.rerun()
                with c4:
                    if p["is_reported"]:
                        if st.button("Clear Report Flag", key=f"adm_p_clr_{p['id']}", use_container_width=True):
                            ok, msg = moderate_project(user_id, p["id"], "clear_report")
                            if ok:
                                st.success(msg)
                                st.rerun()

    with tab_mentor:
        st.caption("Evaluate submitted AI-Practice deliverables so students can earn verified assessed skills & portfolio items.")
        practice_subs = get_practice_submissions_for_mentor()
        if not practice_subs:
            st.info("No AI-Practice submissions waiting for mentor review.")
        else:
            for ps in practice_subs:
                with st.expander(f"{ps['project_title']} — {ps['student_name']} ({ps['status']})", expanded=True):
                    st.write(f"**Summary:** {ps['description']}")
                    st.write(f"**Explanation:** {ps['written_explanation']}")
                    if ps["github_url"]:
                        st.markdown(f"**GitHub:** {ps['github_url']}")
                    if ps["demo_url"]:
                        st.markdown(f"**Demo:** {ps['demo_url']}")
                    with st.form(key=f"adm_mentor_fb_{ps['id']}"):
                        r1, r2, r3, r4 = st.columns(4)
                        wq = r1.slider("Work Quality", 1, 5, 4)
                        ts = r2.slider("Technical Skill", 1, 5, 4)
                        cm = r3.slider("Communication", 1, 5, 4)
                        tm = r4.slider("Timeliness", 1, 5, 4)
                        fb_txt = st.text_area("Mentor Feedback *")
                        sug_txt = st.text_input("Improvement Suggestions")
                        dec = st.selectbox("Decision", ["Approved", "Revision Requested"])
                        if st.form_submit_button("Post Mentor Evaluation", type="primary"):
                            ok, msg = submit_evaluation_feedback(
                                user_id, ps["id"], wq, ts, cm, tm, fb_txt, sug_txt, dec
                            )
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)

    with tab_users:
        st.markdown("#### Registered Accounts")
        users = list_all_users_admin(user_id)
        for u in users:
            uc1, uc2, uc3 = st.columns([2.8, 1, 1.2], vertical_alignment="center")
            uc1.markdown(f"**{esc(u['full_name'])}** (`{esc(u['email'])}`) — `{esc(u['role'])}`")
            uc2.markdown("Active" if u["is_active"] else "Deactivated")
            with uc3:
                if u["id"] != user_id:
                    lbl = "Deactivate" if u["is_active"] else "Activate"
                    if st.button(lbl, key=f"adm_u_tog_{u['id']}", use_container_width=True):
                        ok, msg = toggle_user_active(user_id, u["id"], not u["is_active"])
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)

        st.markdown("#### Recent Applications")
        recent_apps = list_recent_applications_admin(user_id)
        if recent_apps:
            st.dataframe(pd.DataFrame(recent_apps), use_container_width=True, hide_index=True)

    with tab_audit:
        logs = get_audit_logs(user_id)
        if not logs:
            st.info("No administrator actions recorded yet.")
        else:
            st.dataframe(pd.DataFrame(logs), use_container_width=True, hide_index=True)
