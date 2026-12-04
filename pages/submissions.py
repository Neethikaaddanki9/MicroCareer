"""Student Task Workspace, Deliverable Submission, Resubmission, and Feedback viewer."""

from __future__ import annotations

import streamlit as st

from components.theme import esc, navigate_to, render_empty_state, render_page_header, status_badge_html
from services.submission_service import get_student_tasks, save_or_submit_task


def render() -> None:
    """Render the Student Task Workspace and Submission page."""
    user_id = st.session_state.get("user_id")
    if st.session_state.get("user_role") != "student" or not user_id:
        st.error("Access denied. Student account required.")
        return

    render_page_header(
        "Task Workspace & Submissions",
        "Review project instructions, upload or link deliverables, track review statuses, and view mentor feedback.",
        badge="Project Workspace",
    )

    tasks = get_student_tasks(user_id)
    if not tasks:
        render_empty_state(
            "No active project tasks yet",
            "Once an employer accepts your application—or when you start an AI Practice Project—your workspace will appear here.",
            cta_label="Start an AI Practice Project",
            cta_page="practice_projects",
        )
        return

    for task in tasks:
        sid = task["submission_id"]
        with st.container():
            st.markdown(
                f"""
                <div class="mc-card">
                    <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:0.5rem;">
                        <div style="font-size:1.15rem; font-weight:800; color:#14213D;">{esc(task['project_title'])}</div>
                        <div>{status_badge_html(task['status'])} {status_badge_html(task['project_type'])}</div>
                    </div>
                    <div style="font-size:0.84rem; color:#64748B; margin:0.3rem 0;">
                        Provider: {esc(task['provider_name'])} &nbsp;|&nbsp;
                        Deadline: {esc(task['deadline'] or 'Flexible')} &nbsp;|&nbsp;
                        Skills: {esc(', '.join(task['required_skills']))}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            with st.expander(f"Open Workspace: {task['project_title']} ({task['status']})", expanded=(task["status"] != "Approved")):
                i1, i2 = st.columns(2)
                with i1:
                    st.markdown("**Project Instructions**")
                    st.write(task["instructions"])
                    st.markdown("**Expected Deliverables**")
                    st.write(task["deliverables"] or "Submit repository/demo link and explanation.")
                with i2:
                    st.markdown("**Evaluation Criteria**")
                    st.write(task["evaluation_criteria"] or "Quality, technical execution, communication, timeliness.")
                    if task.get("attachment_name"):
                        st.info(f"Current attached file: `{task['attachment_name']}`")

                fb = task.get("latest_feedback")
                if fb:
                    st.markdown("---")
                    st.markdown("#### Reviewer Feedback & Rubric Scores")
                    r1, r2, r3, r4, r5 = st.columns(5)
                    r1.metric("Overall", f"{fb['overall_score']}/5")
                    r2.metric("Work Quality", f"{fb['work_quality_score']}/5")
                    r3.metric("Technical", f"{fb['technical_skill_score']}/5")
                    r4.metric("Communication", f"{fb['communication_score']}/5")
                    r5.metric("Timeliness", f"{fb['timeliness_score']}/5")
                    st.success(f"**Written Feedback:** {fb['written_feedback']}")
                    if fb.get("improvement_suggestions"):
                        st.info(f"**Improvement Suggestions:** {fb['improvement_suggestions']}")

                st.markdown("---")
                if task["status"] == "Approved":
                    st.success("This submission is approved and published to your MicroCareer Portfolio!")
                    if st.button("View in Portfolio", key=f"sub_port_{sid}"):
                        navigate_to("portfolio")
                else:
                    if task["status"] == "Revision Requested":
                        st.warning("Revision requested! Review the feedback above and submit an updated version.")

                    with st.form(key=f"sub_form_{sid}"):
                        sub_title = st.text_input("Submission Title *", value=task.get("title", ""))
                        sub_desc = st.text_area(
                            "Project Summary / Description *",
                            value=task.get("description", ""),
                            placeholder="Summarise what you built and achieved...",
                            height=90,
                        )
                        sub_expl = st.text_area(
                            "Written Explanation / Approach",
                            value=task.get("written_explanation", ""),
                            placeholder="Explain your methodology, tools, and how you tested your work...",
                            height=90,
                        )
                        u1, u2 = st.columns(2)
                        with u1:
                            gh_url = st.text_input(
                                "GitHub Repository URL",
                                value=task.get("github_url", ""),
                                placeholder="https://github.com/username/project",
                            )
                        with u2:
                            demo_url = st.text_input(
                                "Project / Live Demo URL",
                                value=task.get("demo_url", ""),
                                placeholder="https://...",
                            )

                        uploaded_file = st.file_uploader(
                            "Optional File Attachment (.pdf, .zip, .csv, .xlsx, .ipynb, .py, .md, .txt, .png, .jpg — max 5MB)",
                            type=["pdf", "zip", "csv", "xlsx", "ipynb", "py", "md", "txt", "png", "jpg", "jpeg"],
                            key=f"sub_file_{sid}",
                        )

                        b1, b2 = st.columns(2)
                        with b1:
                            save_draft = st.form_submit_button("Save Progress Draft", use_container_width=True)
                        with b2:
                            submit_label = (
                                "Resubmit Revised Work"
                                if task["status"] == "Revision Requested"
                                else "Submit Deliverable for Review"
                            )
                            submit_final = st.form_submit_button(submit_label, type="primary", use_container_width=True)

                        if save_draft or submit_final:
                            file_name = uploaded_file.name if uploaded_file is not None else None
                            file_bytes = uploaded_file.getvalue() if uploaded_file is not None else None
                            ok, msg = save_or_submit_task(
                                user_id=user_id,
                                submission_id=sid,
                                title=sub_title,
                                description=sub_desc,
                                written_explanation=sub_expl,
                                github_url=gh_url,
                                demo_url=demo_url,
                                submit_final=bool(submit_final),
                                attachment_filename=file_name,
                                attachment_bytes=file_bytes,
                            )
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)
