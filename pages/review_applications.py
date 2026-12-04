"""Employer page for reviewing student applications and evaluating submitted deliverables."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from components.theme import esc, render_empty_state, render_page_header, status_badge_html
from database.connection import BASE_DIR
from services.application_service import get_employer_applications, update_application_status
from services.feedback_service import submit_evaluation_feedback
from services.submission_service import get_employer_submissions


def render() -> None:
    """Render the Employer Review Applications & Submissions page."""
    user_id = st.session_state.get("user_id")
    if st.session_state.get("user_role") != "employer" or not user_id:
        st.error("Access denied. Employer account required.")
        return

    render_page_header(
        "Review Applications & Submissions",
        "Evaluate student applicants, accept qualified candidates, review submitted work, and provide rubric feedback.",
        badge="Employer Review Center",
    )

    tab_apps, tab_subs = st.tabs(["Student Applications", "Submitted Deliverables & Feedback"])

    with tab_apps:
        apps = get_employer_applications(user_id)
        if not apps:
            render_empty_state(
                "No student applications received yet",
                "Once your projects are open, incoming student applications will appear here for review.",
            )
        else:
            status_f = st.selectbox(
                "Filter Applications",
                ["All", "Applied", "Under Review", "Accepted", "Rejected", "Withdrawn"],
            )
            filtered = [a for a in apps if status_f == "All" or a["status"] == status_f]
            for app in filtered:
                skills_badges = "".join(
                    f"<span class='mc-badge {'mc-badge-green' if s['source_type'] == 'assessed' else 'mc-badge-slate'}'>"
                    f"{esc(s['name'])} ({esc(s['proficiency'])} • {'Assessed ✓' if s['source_type'] == 'assessed' else 'Self'})"
                    f"</span>"
                    for s in app["student_skills"]
                )
                st.markdown(
                    f"""
                    <div class="mc-card">
                        <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:0.5rem;">
                            <div>
                                <strong style="font-size:1.08rem; color:#14213D;">{esc(app['student_name'])}</strong>
                                <span style="color:#64748B; font-size:0.86rem;"> — {esc(app['course'])} @ {esc(app['college'])} ({esc(app['academic_year'])})</span>
                            </div>
                            <div>{status_badge_html(app['status'])}</div>
                        </div>
                        <div style="font-size:0.86rem; color:#2563EB; font-weight:600; margin:0.25rem 0;">
                            Project: {esc(app['project_title'])} ({esc(app['project_difficulty'])})
                        </div>
                        <div style="font-size:0.9rem; color:#334155; margin:0.4rem 0;">
                            <strong>Message:</strong> {esc(app['message'])}<br/>
                            <strong>Relevant Skills Mentioned:</strong> {esc(app['relevant_skills'] or 'N/A')}
                        </div>
                        <div style="margin-top:0.35rem;">{skills_badges}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if app.get("portfolio_link"):
                    st.caption(f"Applicant Link: {app['portfolio_link']}")

                if app["status"] in ("Applied", "Under Review"):
                    b1, b2, b3, _ = st.columns([1, 1.1, 1, 2])
                    with b1:
                        if st.button("Accept", key=f"emp_acc_{app['id']}", type="primary", use_container_width=True):
                            ok, msg = update_application_status(user_id, app["id"], "Accepted")
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)
                    with b2:
                        if app["status"] == "Applied":
                            if st.button("Mark Under Review", key=f"emp_rev_{app['id']}", use_container_width=True):
                                ok, msg = update_application_status(user_id, app["id"], "Under Review")
                                if ok:
                                    st.success(msg)
                                    st.rerun()
                                else:
                                    st.error(msg)
                    with b3:
                        if st.button("Reject", key=f"emp_rej_{app['id']}", use_container_width=True):
                            ok, msg = update_application_status(user_id, app["id"], "Rejected")
                            if ok:
                                st.warning(msg)
                                st.rerun()
                            else:
                                st.error(msg)

    with tab_subs:
        subs = get_employer_submissions(user_id)
        if not subs:
            render_empty_state(
                "No submissions yet",
                "Accepted students' task workspaces and submitted deliverables will appear here.",
            )
            return

        for sub in subs:
            st.markdown(
                f"""
                <div class="mc-card">
                    <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:0.5rem;">
                        <div>
                            <strong style="font-size:1.1rem; color:#14213D;">{esc(sub['title'] or sub['project_title'])}</strong><br/>
                            <span style="font-size:0.85rem; color:#64748B;">
                                Student: {esc(sub['student_name'])} &nbsp;|&nbsp; Project: {esc(sub['project_title'])}
                            </span>
                        </div>
                        <div>{status_badge_html(sub['status'])}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            with st.expander(f"Inspect & Evaluate Submission #{sub['id']} ({sub['status']})", expanded=(sub["status"] in ("Submitted", "Under Review"))):
                st.markdown(f"**Summary:** {sub['description'] or 'Not provided yet.'}")
                st.markdown(f"**Written Explanation:** {sub['written_explanation'] or 'Not provided yet.'}")
                if sub.get("github_url"):
                    st.markdown(f"**GitHub URL:** [{sub['github_url']}]({sub['github_url']})")
                if sub.get("demo_url"):
                    st.markdown(f"**Demo URL:** [{sub['demo_url']}]({sub['demo_url']})")
                if sub.get("attachment_path") and (BASE_DIR / sub["attachment_path"]).exists():
                    file_bytes = (BASE_DIR / sub["attachment_path"]).read_bytes()
                    st.download_button(
                        label=f"Download Attachment ({sub['attachment_name']})",
                        data=file_bytes,
                        file_name=sub["attachment_name"],
                        key=f"dl_sub_{sub['id']}",
                    )

                if sub["status"] in ("Not Started", "In Progress"):
                    st.info("Waiting for the student to submit deliverables.")
                elif sub["status"] == "Approved":
                    st.success("Submission already approved and published to the student's portfolio.")
                else:
                    st.markdown("---")
                    st.markdown("#### Rubric Evaluation Form (1 = Needs Work, 5 = Excellent)")
                    with st.form(key=f"fb_form_{sub['id']}"):
                        r1, r2, r3, r4 = st.columns(4)
                        with r1:
                            wq = st.slider("Work Quality", 1, 5, 4)
                        with r2:
                            ts = st.slider("Technical Skill", 1, 5, 4)
                        with r3:
                            cm = st.slider("Communication", 1, 5, 4)
                        with r4:
                            tm = st.slider("Timeliness", 1, 5, 4)

                        written_fb = st.text_area(
                            "Written Feedback *",
                            placeholder="Highlight strengths and specific technical observations...",
                            height=90,
                        )
                        suggestions = st.text_area(
                            "Improvement Suggestions",
                            placeholder="Share actionable next steps for growth...",
                            height=70,
                        )
                        decision = st.selectbox(
                            "Evaluation Decision",
                            ["Approved", "Revision Requested", "Under Review"],
                        )

                        if st.form_submit_button("Submit Evaluation", type="primary", use_container_width=True):
                            ok, msg = submit_evaluation_feedback(
                                reviewer_user_id=user_id,
                                submission_id=sub["id"],
                                work_quality_score=wq,
                                technical_skill_score=ts,
                                communication_score=cm,
                                timeliness_score=tm,
                                written_feedback=written_fb,
                                improvement_suggestions=suggestions,
                                decision=decision,
                            )
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)
