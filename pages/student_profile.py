"""Student Profile and Skills Management page."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from components.theme import esc, render_page_header
from database.connection import BASE_DIR
from database.initialize import CORE_SKILLS, PROJECT_CATEGORIES
from services.student_service import (
    calculate_profile_completion,
    get_all_catalog_skills,
    get_student_profile_by_user,
    remove_student_skill,
    save_student_photo,
    update_student_profile,
    upsert_student_skill,
)

INTEREST_OPTIONS = [
    "Data Science",
    "Python Automation",
    "Web Development",
    "Artificial Intelligence & ML",
    "UI/UX Design",
    "Business & Excel Analytics",
    "SQL & Databases",
    "Digital Marketing & Content",
]


def render() -> None:
    """Render the Student Profile & Skills page."""
    user_id = st.session_state.get("user_id")
    if st.session_state.get("user_role") != "student" or not user_id:
        st.error("Access denied. Student account required.")
        return

    student = get_student_profile_by_user(user_id)
    if not student:
        st.error("Student profile not found.")
        return

    pct, missing = calculate_profile_completion(student)
    render_page_header(
        "My Profile & Skills",
        "Keep your academic details, availability, and skills updated for accurate AI project matching.",
        badge=f"Profile Completion: {pct}%",
    )
    st.progress(pct / 100.0)
    if missing:
        st.caption(f"Recommended additions: {', '.join(missing)}")

    tab_profile, tab_skills = st.tabs(["Profile Details & Privacy", "Skills & Proficiency"])

    with tab_profile:
        col_photo, col_form = st.columns([0.9, 2.5])
        with col_photo:
            st.markdown("#### Profile Photo")
            photo_rel = student.get("profile_photo_path", "")
            if photo_rel and (BASE_DIR / photo_rel).exists():
                st.image(str(BASE_DIR / photo_rel), width=160)
            else:
                st.markdown(
                    """
                    <div class="mc-card" style="text-align:center; padding:1.8rem 1rem;">
                        <div style="font-size:2rem; font-weight:800; color:#2563EB;">MC</div>
                        <div style="font-size:0.8rem; color:#64748B;">No photo uploaded</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            uploaded_photo = st.file_uploader(
                "Upload photo (PNG/JPG/WEBP, max 5MB)",
                type=["png", "jpg", "jpeg", "webp"],
                key="sp_photo_upload",
            )
            if uploaded_photo is not None:
                if st.button("Save Profile Photo", key="sp_save_photo"):
                    ok, msg = save_student_photo(user_id, uploaded_photo.name, uploaded_photo.getvalue())
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

        with col_form:
            with st.form("student_profile_form"):
                p1, p2 = st.columns(2)
                with p1:
                    full_name = st.text_input("Full Name *", value=student["full_name"])
                    college = st.text_input("College / University *", value=student["college"])
                    course = st.text_input("Course / Degree *", value=student["course"])
                with p2:
                    year_opts = ["1st Year", "2nd Year", "3rd Year", "4th Year / Final Year", "Postgraduate"]
                    cur_year = student["academic_year"] if student["academic_year"] in year_opts else year_opts[0]
                    academic_year = st.selectbox("Academic Year *", year_opts, index=year_opts.index(cur_year))
                    weekly_hours = st.slider(
                        "Weekly Availability (Hours/Week)",
                        min_value=2,
                        max_value=40,
                        value=int(student.get("weekly_availability_hours", 8)),
                    )
                    portfolio_public = st.checkbox(
                        "Make my MicroCareer Portfolio publicly shareable",
                        value=bool(student.get("portfolio_public", True)),
                    )

                about_me = st.text_area("About Me", value=student.get("about_me", ""), height=100)

                existing_interests = student.get("interests", [])
                merged_interests = sorted(set(INTEREST_OPTIONS + existing_interests))
                interests = st.multiselect("Interests", merged_interests, default=existing_interests)

                existing_cats = [c for c in student.get("preferred_categories", []) if c in PROJECT_CATEGORIES]
                preferred_categories = st.multiselect(
                    "Preferred Project Categories",
                    PROJECT_CATEGORIES,
                    default=existing_cats,
                )

                l1, l2 = st.columns(2)
                with l1:
                    github_url = st.text_input(
                        "GitHub Profile URL (optional)",
                        value=student.get("github_url", ""),
                        placeholder="https://github.com/username",
                    )
                with l2:
                    portfolio_url = st.text_input(
                        "External Portfolio / LinkedIn URL (optional)",
                        value=student.get("portfolio_url", ""),
                        placeholder="https://yourportfolio.example",
                    )

                if st.form_submit_button("Save Profile Changes", type="primary", use_container_width=True):
                    ok, msg = update_student_profile(
                        user_id=user_id,
                        full_name=full_name,
                        college=college,
                        course=course,
                        academic_year=academic_year,
                        about_me=about_me,
                        interests=interests,
                        preferred_categories=preferred_categories,
                        weekly_availability_hours=weekly_hours,
                        github_url=github_url,
                        portfolio_url=portfolio_url,
                        portfolio_public=portfolio_public,
                    )
                    if ok:
                        st.session_state["user_name"] = full_name.strip()
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    with tab_skills:
        st.info(
            "Verification Policy: Skills you add manually are labelled **Self-Reported**. "
            "Skills only become **Assessed ✓** after you submit a project deliverable and receive an Approved evaluation."
        )

        catalog_skills = [s["name"] for s in get_all_catalog_skills()] or [s for s, _ in CORE_SKILLS]

        s_add1, s_add2 = st.columns(2)
        with s_add1:
            with st.form("add_catalog_skill_form"):
                st.markdown("**Add / Update Core Skill**")
                sel_skill = st.selectbox("Select Skill", catalog_skills)
                sel_level = st.selectbox("Proficiency Level", ["Beginner", "Intermediate", "Advanced"])
                if st.form_submit_button("Save Skill", type="primary", use_container_width=True):
                    ok, msg = upsert_student_skill(user_id, sel_skill, sel_level)
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

        with s_add2:
            with st.form("add_custom_skill_form"):
                st.markdown("**Add Custom Skill**")
                cust_skill = st.text_input("Custom Skill Name", placeholder="e.g., Power BI, React, TensorFlow")
                cust_level = st.selectbox("Proficiency Level", ["Beginner", "Intermediate", "Advanced"], key="cust_lvl")
                if st.form_submit_button("Add Custom Skill", use_container_width=True):
                    ok, msg = upsert_student_skill(user_id, cust_skill, cust_level, category="Custom")
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

        st.markdown("#### Your Current Skills")
        if not student["skills"]:
            st.caption("No skills added yet.")
        else:
            assessed = [s for s in student["skills"] if s["source_type"] == "assessed"]
            self_rep = [s for s in student["skills"] if s["source_type"] == "self_reported"]

            if assessed:
                st.markdown("**Assessed Skills (Verified via Approved Projects)**")
                for sk in assessed:
                    st.markdown(
                        f"<div class='mc-card' style='padding:0.75rem 1rem; border-left:4px solid #16A34A;'>"
                        f"<strong>{esc(sk['name'])}</strong> &nbsp; "
                        f"<span class='mc-badge mc-badge-green'>Assessed ✓</span> "
                        f"<span class='mc-badge mc-badge-navy'>{esc(sk['proficiency'])}</span> "
                        f"<span style='font-size:0.82rem; color:#64748B;'>Verified in {sk['verified_project_count']} approved project(s)</span>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )

            if self_rep:
                st.markdown("**Self-Reported Skills**")
                for sk in self_rep:
                    col_info, col_del = st.columns([4, 1], vertical_alignment="center")
                    with col_info:
                        st.markdown(
                            f"<div class='mc-card' style='padding:0.7rem 1rem;'>"
                            f"<strong>{esc(sk['name'])}</strong> &nbsp; "
                            f"<span class='mc-badge mc-badge-slate'>Self-Reported</span> "
                            f"<span class='mc-badge mc-badge-blue'>{esc(sk['proficiency'])}</span>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )
                    with col_del:
                        if st.button("Remove", key=f"rm_sk_{sk['student_skill_id']}", use_container_width=True):
                            ok, msg = remove_student_skill(user_id, sk["student_skill_id"])
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)
