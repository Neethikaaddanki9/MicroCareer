"""Career-Readiness Tracker page showing learning progress and next project recommendations."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from components.dashboard_cards import render_metric_card
from components.project_card import render_project_card
from components.theme import esc, navigate_to, render_page_header
from services.career_service import get_career_readiness_summary
from services.project_service import get_student_bookmarks


def render() -> None:
    """Render the Career-Readiness Tracker page."""
    user_id = st.session_state.get("user_id")
    if st.session_state.get("user_role") != "student" or not user_id:
        st.error("Access denied. Student account required.")
        return

    summary = get_career_readiness_summary(user_id)
    if not summary:
        st.error("Could not load career tracker data.")
        return

    render_page_header(
        "Career-Readiness Tracker",
        "Monitor your demonstrated skills, project categories explored, evaluation trends, and recommended next learning steps.",
        badge="Learning Progress Indicator",
    )

    st.info(
        "**Important Note:** This tracker is a transparent **learning progress indicator** built from your profile, "
        "completed micro-projects, and rubric feedback. It is **not** a guaranteed employment prediction."
    )

    # Top KPI Row
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_metric_card("Readiness Indicator", f"{summary['readiness_index']}/100", "Composite learning progress", "#2563EB")
    with k2:
        render_metric_card("Projects Completed", summary["completed_projects_count"], "Approved portfolio items", "#16A34A")
    with k3:
        render_metric_card("Skills Demonstrated", len(summary["assessed_skills"]), "Assessed via projects", "#14213D")
    with k4:
        avg_sc = f"{summary['average_overall_score']}/5.0" if summary["average_overall_score"] else "N/A"
        render_metric_card("Avg Rubric Score", avg_sc, "Across evaluated tasks", "#D97706")

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)

    col_left, col_right = st.columns(2)
    with col_left:
        st.markdown("#### Skills Demonstrated vs Skills to Develop")
        if summary["assessed_skills"]:
            st.markdown("**Demonstrated (Assessed):**")
            st.markdown(
                "".join(
                    f"<span class='mc-badge mc-badge-green'>{esc(s['name'])} ({esc(s['proficiency'])})</span>"
                    for s in summary["assessed_skills"]
                ),
                unsafe_allow_html=True,
            )
        else:
            st.caption("Complete and receive approval on a project to earn your first assessed skills.")

        st.markdown("**Skills Needing Improvement / Recommended Next:**")
        if summary["skills_needing_improvement"]:
            st.markdown(
                "".join(
                    f"<span class='mc-badge mc-badge-amber'>{esc(s)}</span>"
                    for s in summary["skills_needing_improvement"]
                ),
                unsafe_allow_html=True,
            )
        else:
            st.caption("Your skills align well with current project listings.")

        st.markdown("#### Categories Explored")
        if summary["categories_explored"]:
            st.markdown(
                "".join(
                    f"<span class='mc-badge mc-badge-blue'>{esc(c)}</span>"
                    for c in summary["categories_explored"]
                ),
                unsafe_allow_html=True,
            )
        else:
            st.caption("No completed categories recorded yet.")

    with col_right:
        st.markdown("#### Feedback & Rubric Trends")
        trends = summary.get("feedback_trends", [])
        if trends:
            df_t = pd.DataFrame(trends)
            fig = px.line(
                df_t,
                x="date",
                y=["overall", "work_quality", "technical_skill", "communication", "timeliness"],
                markers=True,
                title="Evaluation Score Progress (1–5 Scale)",
            )
            fig.update_layout(
                yaxis_range=[0, 5.3],
                height=300,
                margin=dict(l=10, r=10, t=40, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.caption("Submit and receive rubric feedback on your tasks to unlock progress trend charts.")

    st.markdown("<div class='mc-divider'></div>", unsafe_allow_html=True)

    st.markdown("#### Personalised Learning Recommendations")
    if summary["learning_recommendations"]:
        for rec_text in summary["learning_recommendations"]:
            st.markdown(f"- {rec_text}")
    else:
        st.success("Great progress! Keep building projects in new categories to broaden your portfolio.")

    st.markdown("<div class='mc-divider'></div>", unsafe_allow_html=True)
    st.markdown("### Recommended Next Project")
    next_rec = summary.get("next_recommended_project")
    if next_rec:
        bookmarks = set(get_student_bookmarks(user_id))
        render_project_card(
            next_rec.project,
            user_id=user_id,
            user_role="student",
            bookmarked_ids=bookmarks,
            recommendation=next_rec,
            key_prefix="ct_next",
        )
    else:
        st.info("No new open projects to suggest right now—try generating an AI Practice Project!")
        if st.button("Open AI Practice Studio", type="primary"):
            navigate_to("practice_projects")
