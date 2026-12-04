"""AI-Generated Practice Projects Studio for on-demand skill practice."""

from __future__ import annotations

import streamlit as st

from components.theme import esc, navigate_to, render_page_header
from database.initialize import CORE_SKILLS, PROJECT_CATEGORIES
from services.practice_generator import generate_practice_brief, save_and_start_practice_project

SKILL_NAMES = [s for s, _ in CORE_SKILLS]


def render() -> None:
    """Render the AI Practice Project Generator page."""
    user_id = st.session_state.get("user_id")
    if st.session_state.get("user_role") != "student" or not user_id:
        st.error("Access denied. Student account required.")
        return

    render_page_header(
        "AI Practice Project Studio",
        "Generate structured beginner, intermediate, or advanced practice briefs anytime—even when real-business slots are full. Practice projects are clearly labelled as learning exercises, not client work.",
        badge="Practice Mode",
    )

    with st.form("practice_gen_form"):
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            skill = st.selectbox("Target Skill", SKILL_NAMES)
        with c2:
            difficulty = st.selectbox("Difficulty Level", ["Beginner", "Intermediate", "Advanced"])
        with c3:
            duration = st.selectbox("Estimated Duration", ["1 Week", "2 Weeks", "3 Weeks", "4 Weeks"])
        with c4:
            category = st.selectbox("Project Category", PROJECT_CATEGORIES)

        if st.form_submit_button("Generate Practice Project Brief", type="primary", use_container_width=True):
            brief = generate_practice_brief(skill, difficulty, duration, category)
            st.session_state["generated_practice_brief"] = brief

    brief = st.session_state.get("generated_practice_brief")
    if brief:
        st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
        skills_html = "".join(
            f"<span class='mc-badge mc-badge-blue'>{esc(s)}</span>" for s in brief["required_skills"]
        )
        st.markdown(
            f"""
            <div class="mc-card" style="border-left:4px solid #2563EB;">
                <span class="mc-badge mc-badge-blue">AI Practice Project</span>
                <span class="mc-badge mc-badge-slate">Practice Only (Not Client Work)</span>
                <span class="mc-badge mc-badge-navy">{esc(brief['difficulty'])}</span>
                <span class="mc-badge mc-badge-slate">{esc(brief['estimated_duration'])}</span>
                <div style="font-size:1.25rem; font-weight:800; color:#14213D; margin:0.5rem 0 0.35rem 0;">{esc(brief['title'])}</div>
                <div style="font-size:0.85rem; color:#64748B; margin-bottom:0.75rem;">
                    Provider: {esc(brief['provider_label'])} &nbsp;|&nbsp; Category: {esc(brief['category'])}
                </div>
                <div>{skills_html}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        b1, b2 = st.columns(2)
        with b1:
            st.markdown("#### Problem Statement")
            st.write(brief["problem_statement"])
            st.markdown("#### Objectives")
            st.text(brief["objectives"])
            st.markdown("#### Step-by-Step Instructions")
            st.text(brief["instructions"])
        with b2:
            st.markdown("#### Expected Deliverables")
            st.write(brief["deliverables"])
            st.markdown("#### Evaluation Criteria")
            st.write(brief["evaluation_criteria"])

        a1, a2 = st.columns([1.4, 2.6])
        with a1:
            if st.button("Save & Start in Task Workspace", type="primary", use_container_width=True, key="start_practice_btn"):
                ok, msg, _ = save_and_start_practice_project(user_id, brief)
                if ok:
                    st.session_state.pop("generated_practice_brief", None)
                    st.success(msg)
                    navigate_to("submissions")
                else:
                    st.error(msg)
