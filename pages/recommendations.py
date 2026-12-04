"""AI-Based Project Matching & Explainable Recommendations page."""

from __future__ import annotations

import streamlit as st

from components.project_card import render_project_card
from components.theme import esc, navigate_to, render_empty_state, render_page_header
from services.application_service import get_student_applications
from services.project_service import get_student_bookmarks, list_open_projects
from services.recommendation_engine import recommend_projects
from services.student_service import get_student_profile_by_user


def render() -> None:
    """Render AI Recommendations with match percentage, skill gaps, and score breakdown."""
    user_id = st.session_state.get("user_id")
    if st.session_state.get("user_role") != "student" or not user_id:
        st.error("Access denied. Please sign in as a student to view personalised AI recommendations.")
        return

    student = get_student_profile_by_user(user_id)
    if not student:
        st.error("Student profile not found.")
        return

    render_page_header(
        "AI Project Recommendations",
        "Deterministic match scores computed from your skills, proficiency levels, interests, availability, and TF-IDF similarity.",
        badge="TF-IDF + Rule Scoring Engine",
    )

    if not student["skills"]:
        st.warning(
            "Your skill profile is currently empty. Add at least 2–3 skills in Profile & Skills to unlock stronger personalised matches."
        )
        if st.button("Update My Skills", type="primary"):
            navigate_to("student_profile")

    include_practice = st.checkbox("Include AI Practice Projects in recommendations", value=True)
    exclude_applied = st.checkbox("Hide projects I have already applied to", value=True)

    open_projects = list_open_projects(include_practice=include_practice)
    if exclude_applied:
        applied_ids = {a["project_id"] for a in get_student_applications(user_id)}
        open_projects = [p for p in open_projects if p["id"] not in applied_ids]

    if not open_projects:
        render_empty_state(
            "No candidate projects available right now",
            "You have applied to all currently open projects, or none match the filter. Generate a custom AI Practice Project instead!",
            cta_label="Open AI Practice Studio",
            cta_page="practice_projects",
        )
        return

    recommendations = recommend_projects(student, open_projects)
    bookmarks = set(get_student_bookmarks(user_id))

    for rec in recommendations[:10]:
        render_project_card(
            rec.project,
            user_id=user_id,
            user_role="student",
            bookmarked_ids=bookmarks,
            recommendation=rec,
            key_prefix="airec",
        )
        with st.expander(f"See AI Match Breakdown for '{rec.project['title']}'", expanded=False):
            b = rec.score_breakdown
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Skill Overlap (48%)", f"{b['skill_overlap']}%")
            m2.metric("Proficiency Fit (20%)", f"{b['proficiency_fit']}%")
            m3.metric("TF-IDF Similarity (18%)", f"{b['tfidf_similarity']}%")
            m4.metric("Interest & Hours (14%)", f"{b['interest_availability']}%")
            st.markdown(
                f"**Matched Skills:** {', '.join(rec.matched_skills) if rec.matched_skills else 'None yet'}  \n"
                f"**Missing Skills:** {', '.join(rec.missing_skills) if rec.missing_skills else 'None'}  \n"
                f"**Suggested Next Skill:** `{esc(rec.suggested_next_skill)}`  \n"
                f"**Explanation:** {esc(rec.reason)}"
            )
