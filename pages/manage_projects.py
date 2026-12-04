"""Employer Project Posting, Drafts, and Owned Listing Management page."""

from __future__ import annotations

from datetime import date, timedelta

import streamlit as st

from components.theme import esc, render_empty_state, render_page_header, status_badge_html
from database.initialize import CORE_SKILLS, PROJECT_CATEGORIES
from services.project_service import (
    close_employer_project,
    create_or_update_employer_project,
    get_employer_profile_by_user,
    get_employer_projects,
)
from services.student_service import get_all_catalog_skills


def render() -> None:
    """Render the Employer Manage Projects page."""
    user_id = st.session_state.get("user_id")
    if st.session_state.get("user_role") != "employer" or not user_id:
        st.error("Access denied. Employer account required.")
        return

    emp = get_employer_profile_by_user(user_id)
    if not emp:
        st.error("Employer profile not found.")
        return

    render_page_header(
        "Manage Projects",
        "Create new micro-project listings, save drafts, or edit your organisation's existing postings.",
        badge="Employer Listings",
    )

    skill_opts = [s["name"] for s in get_all_catalog_skills()] or [s for s, _ in CORE_SKILLS]

    tab_create, tab_list = st.tabs(["Post New Project", "My Posted Projects"])

    with tab_create:
        if emp["approval_status"] != "approved":
            st.warning(
                "Your organisation account is pending admin approval. You can still **Save as Draft** now and publish after approval."
            )
        with st.form("create_project_form"):
            c1, c2 = st.columns(2)
            with c1:
                title = st.text_input("Project Title *", placeholder="e.g., Customer Feedback Sentiment Summary")
                category = st.selectbox("Category *", PROJECT_CATEGORIES)
                difficulty = st.selectbox("Difficulty *", ["Beginner", "Intermediate", "Advanced"])
                payment_status = st.selectbox("Payment Status *", ["Paid", "Volunteer"])
            with c2:
                duration_weeks = st.number_input("Duration (Weeks) *", min_value=1, max_value=12, value=2)
                est_dur = st.text_input("Estimated Duration Label", value="2 Weeks")
                deadline = st.date_input("Application / Completion Deadline", value=date.today() + timedelta(weeks=3))
                positions = st.number_input("Number of Positions *", min_value=1, max_value=20, value=2)

            req_skills = st.multiselect("Required Skills *", skill_opts)
            custom_skills = st.text_input("Additional Custom Skills (comma-separated, optional)")
            description = st.text_area("Project Description *", height=100, placeholder="Describe the problem, context, and scope...")
            requirements = st.text_area("Prerequisites / Requirements", height=70)
            deliverables = st.text_area("Expected Deliverables *", height=80, placeholder="e.g., GitHub repo, Jupyter notebook, summary PDF...")
            eval_criteria = st.text_area("Evaluation Criteria *", height=80, placeholder="e.g., Code clarity, accuracy, documentation...")

            b1, b2 = st.columns(2)
            with b1:
                draft_btn = st.form_submit_button("Save as Draft", use_container_width=True)
            with b2:
                pub_btn = st.form_submit_button("Submit / Publish Project", type="primary", use_container_width=True)

            if draft_btn or pub_btn:
                all_skills = list(req_skills) + [s.strip() for s in custom_skills.split(",") if s.strip()]
                ok, msg, _ = create_or_update_employer_project(
                    user_id=user_id,
                    title=title,
                    description=description,
                    category=category,
                    required_skills=all_skills,
                    difficulty=difficulty,
                    estimated_duration=est_dur,
                    duration_weeks=int(duration_weeks),
                    deadline=deadline.isoformat(),
                    positions_available=int(positions),
                    payment_status=payment_status,
                    deliverables=deliverables,
                    evaluation_criteria=eval_criteria,
                    requirements=requirements,
                    save_as_draft=bool(draft_btn),
                )
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    with tab_list:
        projects = get_employer_projects(user_id)
        if not projects:
            render_empty_state(
                "No projects posted yet",
                "Use the 'Post New Project' tab to create your first scoped micro-project for students.",
            )
            return

        for proj in projects:
            pid = proj["id"]
            skills_html = "".join(f"<span class='mc-badge mc-badge-blue'>{esc(s)}</span>" for s in proj["skill_names"])
            st.markdown(
                f"""
                <div class="mc-card">
                    <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:0.5rem;">
                        <div style="font-size:1.15rem; font-weight:800; color:#14213D;">{esc(proj['title'])}</div>
                        <div>{status_badge_html(proj['status'])} {status_badge_html(proj['payment_status'])}</div>
                    </div>
                    <div style="font-size:0.84rem; color:#64748B; margin:0.3rem 0;">
                        {esc(proj['category'])} &nbsp;|&nbsp; {esc(proj['difficulty'])} &nbsp;|&nbsp;
                        Duration: {esc(proj['estimated_duration'])} &nbsp;|&nbsp; Positions: {proj['positions_available']}
                    </div>
                    <div style="font-size:0.9rem; color:#334155; margin-bottom:0.5rem;">{esc(proj['description'])}</div>
                    <div>{skills_html}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            e_col, c_col = st.columns([2.2, 1])
            with e_col:
                with st.expander(f"Edit Listing: {proj['title']}", expanded=False):
                    with st.form(key=f"edit_proj_{pid}"):
                        ed_title = st.text_input("Title *", value=proj["title"])
                        ed_desc = st.text_area("Description *", value=proj["description"], height=90)
                        ed_cat = st.selectbox(
                            "Category",
                            PROJECT_CATEGORIES,
                            index=PROJECT_CATEGORIES.index(proj["category"]) if proj["category"] in PROJECT_CATEGORIES else 0,
                        )
                        diffs = ["Beginner", "Intermediate", "Advanced"]
                        ed_diff = st.selectbox("Difficulty", diffs, index=diffs.index(proj["difficulty"]))
                        pays = ["Paid", "Volunteer"]
                        ed_pay = st.selectbox("Payment Status", pays, index=pays.index(proj["payment_status"]) if proj["payment_status"] in pays else 1)
                        ed_dur = st.text_input("Estimated Duration", value=proj["estimated_duration"])
                        ed_weeks = st.number_input("Duration Weeks", min_value=1, max_value=12, value=int(proj["duration_weeks"]))
                        ed_pos = st.number_input("Positions", min_value=1, max_value=20, value=int(proj["positions_available"]))
                        merged_opts = sorted(set(skill_opts + proj["skill_names"]))
                        ed_skills = st.multiselect("Required Skills *", merged_opts, default=proj["skill_names"])
                        ed_deliv = st.text_area("Deliverables", value=proj.get("deliverables", ""), height=70)
                        ed_eval = st.text_area("Evaluation Criteria", value=proj.get("evaluation_criteria", ""), height=70)

                        s1, s2 = st.columns(2)
                        with s1:
                            save_draft = st.form_submit_button("Save as Draft")
                        with s2:
                            save_pub = st.form_submit_button("Save & Publish", type="primary")

                        if save_draft or save_pub:
                            ok, msg, _ = create_or_update_employer_project(
                                user_id=user_id,
                                title=ed_title,
                                description=ed_desc,
                                category=ed_cat,
                                required_skills=ed_skills,
                                difficulty=ed_diff,
                                estimated_duration=ed_dur,
                                duration_weeks=int(ed_weeks),
                                deadline=proj.get("deadline", ""),
                                positions_available=int(ed_pos),
                                payment_status=ed_pay,
                                deliverables=ed_deliv,
                                evaluation_criteria=ed_eval,
                                requirements=proj.get("requirements", ""),
                                save_as_draft=bool(save_draft),
                                project_id=pid,
                            )
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)

            with c_col:
                if proj["status"] == "open":
                    if st.button("Close Listing", key=f"close_proj_{pid}", use_container_width=True):
                        ok, msg = close_employer_project(user_id, pid)
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
