"""Searchable and filterable Project Catalogue marketplace."""

from __future__ import annotations

import math

import streamlit as st

from components.navbar import render_public_navbar
from components.project_card import render_project_card
from components.theme import render_empty_state, render_page_header
from database.initialize import CORE_SKILLS, PROJECT_CATEGORIES
from services.project_service import get_student_bookmarks, list_open_projects
from services.recommendation_engine import recommend_projects
from services.student_service import get_all_catalog_skills, get_student_profile_by_user

PAGE_SIZE = 6


def render() -> None:
    """Render the Project Catalogue page for students, guests, employers, and admins."""
    user_id = st.session_state.get("user_id")
    user_role = st.session_state.get("user_role")

    if not user_id:
        render_public_navbar()

    render_page_header(
        "Explore Micro-Projects",
        "Search short, beginner-friendly real-business opportunities and AI practice projects. Sample/demo listings are clearly labelled.",
        badge="Project Marketplace",
    )

    preset_cat = st.session_state.pop("explore_category_preset", None)
    all_skills = ["All"] + ([s["name"] for s in get_all_catalog_skills()] or [s for s, _ in CORE_SKILLS])
    all_cats = ["All"] + PROJECT_CATEGORIES

    default_cat_idx = all_cats.index(preset_cat) if preset_cat in all_cats else 0

    with st.container():
        f1, f2, f3 = st.columns([2.2, 1.2, 1.2])
        with f1:
            search_q = st.text_input("Search by title, keyword, skill, or provider", placeholder="e.g., Python, Excel, Sales, SQL...")
        with f2:
            skill_f = st.selectbox("Skill", all_skills)
        with f3:
            cat_f = st.selectbox("Category", all_cats, index=default_cat_idx)

        f4, f5, f6, f7 = st.columns([1.1, 1.1, 1.1, 1.1])
        with f4:
            diff_f = st.selectbox("Difficulty", ["All", "Beginner", "Intermediate", "Advanced"])
        with f5:
            dur_f = st.selectbox("Duration", ["All", "1 Week or less", "2-3 Weeks", "4+ Weeks"])
        with f6:
            type_f = st.selectbox("Project Type", ["All", "Real-Business", "AI-Practice"])
        with f7:
            saved_only = st.checkbox("Saved Bookmarks Only", value=False, disabled=(user_role != "student"))

    projects = list_open_projects(
        search_query=search_q,
        skill_filter=skill_f,
        category_filter=cat_f,
        difficulty_filter=diff_f,
        duration_filter=dur_f,
        project_type_filter=type_f,
    )

    bookmarks = set(get_student_bookmarks(user_id)) if (user_id and user_role == "student") else set()
    if saved_only and user_role == "student":
        projects = [p for p in projects if p["id"] in bookmarks]

    rec_map = {}
    if user_id and user_role == "student" and projects:
        student = get_student_profile_by_user(user_id)
        if student:
            for r in recommend_projects(student, projects):
                rec_map[r.project["id"]] = r

    st.caption(f"Showing {len(projects)} matching project(s).")

    if not projects:
        render_empty_state(
            "No projects match your current filters",
            "Try clearing a filter, or generate a custom AI Practice Project tailored to your target skill.",
            cta_label="Generate AI Practice Project" if user_role == "student" else "",
            cta_page="practice_projects" if user_role == "student" else "",
        )
        return

    # Pagination
    total_pages = max(1, math.ceil(len(projects) / PAGE_SIZE))
    page_num = st.session_state.get("catalog_page_num", 1)
    if page_num > total_pages:
        page_num = 1

    start_idx = (page_num - 1) * PAGE_SIZE
    page_projects = projects[start_idx : start_idx + PAGE_SIZE]

    for proj in page_projects:
        render_project_card(
            proj,
            user_id=user_id,
            user_role=user_role,
            bookmarked_ids=bookmarks,
            recommendation=rec_map.get(proj["id"]),
            key_prefix="explore",
        )

    if total_pages > 1:
        p_prev, p_info, p_next = st.columns([1, 2, 1])
        with p_prev:
            if st.button("← Previous", disabled=(page_num <= 1), use_container_width=True):
                st.session_state["catalog_page_num"] = page_num - 1
                st.rerun()
        with p_info:
            st.markdown(
                f"<div style='text-align:center; padding-top:0.4rem; font-weight:600; color:#475569;'>Page {page_num} of {total_pages}</div>",
                unsafe_allow_html=True,
            )
        with p_next:
            if st.button("Next →", disabled=(page_num >= total_pages), use_container_width=True):
                st.session_state["catalog_page_num"] = page_num + 1
                st.rerun()
