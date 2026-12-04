"""Reusable project marketplace card with details, match insights, bookmarking, and apply actions."""

from __future__ import annotations

from typing import Dict, Optional, Set

import streamlit as st

from components.theme import esc, navigate_to, status_badge_html
from services.application_service import apply_to_project
from services.project_service import report_project, toggle_bookmark
from services.recommendation_engine import RecommendationResult


def render_project_card(
    project: Dict,
    user_id: Optional[int] = None,
    user_role: Optional[str] = None,
    bookmarked_ids: Optional[Set[int]] = None,
    recommendation: Optional[RecommendationResult] = None,
    key_prefix: str = "cat",
) -> None:
    """Render an interactive project listing card."""
    pid = project["id"]
    bookmarked = bool(bookmarked_ids and pid in bookmarked_ids)

    skills_html = "".join(
        f"<span class='mc-badge mc-badge-blue'>{esc(s)}</span>" for s in project.get("skill_names", [])
    )
    demo_badge = (
        "<span class='mc-badge mc-badge-amber'>Sample / Demo Listing</span>"
        if project.get("is_demo") and project.get("project_type") != "AI-Practice"
        else ""
    )
    type_badge = status_badge_html(project.get("project_type", "Real-Business"))
    pay_badge = status_badge_html(project.get("payment_status", "Volunteer"))
    diff_badge = f"<span class='mc-badge mc-badge-navy'>{esc(project.get('difficulty', 'Beginner'))}</span>"

    match_html = ""
    if recommendation is not None:
        pct = recommendation.match_percentage
        cls = "mc-match-high" if pct >= 75 else ("mc-match-mid" if pct >= 45 else "mc-match-low")
        match_html = f"<span class='mc-match-pill {cls}'>AI Match: {pct}%</span>"

    st.markdown(
        f"""
        <div class="mc-card">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:0.5rem; margin-bottom:0.45rem;">
                <div>
                    {type_badge} {pay_badge} {diff_badge} {demo_badge}
                </div>
                <div>{match_html}</div>
            </div>
            <div style="font-size:1.15rem; font-weight:800; color:#14213D; margin-bottom:0.2rem;">{esc(project['title'])}</div>
            <div style="font-size:0.84rem; color:#64748B; font-weight:600; margin-bottom:0.65rem;">
                Provider: {esc(project.get('provider_label', 'MicroCareer'))} &nbsp;|&nbsp;
                Category: {esc(project.get('category', ''))} &nbsp;|&nbsp;
                Duration: {esc(project.get('estimated_duration', ''))} &nbsp;|&nbsp;
                Positions: {esc(project.get('positions_available', 1))} &nbsp;|&nbsp;
                Deadline: {esc(project.get('deadline') or 'Flexible')}
            </div>
            <div style="font-size:0.93rem; color:#334155; line-height:1.55; margin-bottom:0.75rem;">
                {esc(project['description'])}
            </div>
            <div style="margin-bottom:0.25rem;">{skills_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if recommendation is not None:
        matched_str = ", ".join(recommendation.matched_skills) if recommendation.matched_skills else "None yet"
        missing_str = ", ".join(recommendation.missing_skills) if recommendation.missing_skills else "None"
        st.caption(
            f"Matched skills: {matched_str}  |  Missing skills: {missing_str}  |  "
            f"Why recommended: {recommendation.reason}  |  Suggested next skill: {recommendation.suggested_next_skill}"
        )

    btn_cols = st.columns([1.4, 1.2, 1.0])
    with btn_cols[0]:
        with st.expander("View Full Details & Apply", expanded=False):
            st.markdown(f"**Requirements:** {project.get('requirements') or 'See required skills above.'}")
            st.markdown(f"**Deliverables:** {project.get('deliverables') or 'Working files/repo and summary.'}")
            st.markdown(f"**Evaluation Criteria:** {project.get('evaluation_criteria') or 'Quality, accuracy, and clarity.'}")
            if project.get("instructions"):
                st.markdown("**Instructions:**")
                st.text(project["instructions"])

            st.markdown("---")
            if user_role == "student" and user_id:
                with st.form(key=f"{key_prefix}_apply_form_{pid}"):
                    msg = st.text_area(
                        "Short Application Message",
                        placeholder="Explain why you are interested and how your skills fit this project...",
                        height=90,
                    )
                    rel_skills = st.text_input(
                        "Relevant Skills",
                        value=", ".join(project.get("skill_names", [])),
                    )
                    port_link = st.text_input(
                        "Optional GitHub / Portfolio Link",
                        placeholder="https://github.com/yourusername",
                    )
                    submit_label = (
                        "Start Practice Project"
                        if project.get("project_type") == "AI-Practice"
                        else "Submit Application"
                    )
                    if st.form_submit_button(submit_label, type="primary"):
                        ok, res_msg = apply_to_project(user_id, pid, msg, rel_skills, port_link)
                        if ok:
                            st.success(res_msg)
                        else:
                            st.error(res_msg)
            elif not user_id:
                st.info("Log in or create a student account to apply for this project.")
                if st.button("Login / Register to Apply", key=f"{key_prefix}_login_apply_{pid}", type="primary"):
                    navigate_to("login")
            else:
                st.caption("Applications are available to student accounts.")

    with btn_cols[1]:
        if user_role == "student" and user_id:
            bm_label = "Saved ✓" if bookmarked else "Save Project"
            if st.button(bm_label, key=f"{key_prefix}_bm_{pid}", use_container_width=True):
                _, bm_msg = toggle_bookmark(user_id, pid)
                st.toast(bm_msg)
                st.rerun()

    with btn_cols[2]:
        if user_id:
            with st.expander("Report", expanded=False):
                reason = st.text_input("Reason", key=f"{key_prefix}_rep_reason_{pid}", placeholder="Describe issue...")
                if st.button("Submit Report", key=f"{key_prefix}_rep_btn_{pid}"):
                    ok, rep_msg = report_project(pid, reason)
                    if ok:
                        st.success(rep_msg)
                    else:
                        st.warning(rep_msg)
