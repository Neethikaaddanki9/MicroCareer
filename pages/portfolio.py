"""Student Portfolio & Recruiter-Ready Public Portfolio view."""

from __future__ import annotations

import streamlit as st

from components.navbar import render_public_navbar
from components.theme import esc, navigate_to, render_empty_state, render_page_header
from database.connection import BASE_DIR
from services.portfolio_service import get_public_portfolio_by_slug, get_student_portfolio_by_user


def _render_portfolio_content(portfolio: dict, is_public_view: bool = False) -> None:
    """Render portfolio profile, skills, and approved projects without exposing private data."""
    photo_rel = portfolio.get("profile_photo_path", "")
    col_head1, col_head2 = st.columns([0.9, 3.2], vertical_alignment="center")
    with col_head1:
        if photo_rel and (BASE_DIR / photo_rel).exists():
            st.image(str(BASE_DIR / photo_rel), width=130)
        else:
            initials = "".join([w[0].upper() for w in portfolio["full_name"].split()[:2]]) or "MC"
            st.markdown(
                f"""
                <div style="width:110px; height:110px; border-radius:16px; background:#14213D; color:#FFFFFF;
                            display:flex; align-items:center; justify-content:center; font-size:2rem; font-weight:800;">
                    {esc(initials)}
                </div>
                """,
                unsafe_allow_html=True,
            )

    with col_head2:
        links_html = ""
        if portfolio.get("github_url"):
            links_html += f"<a href='{esc(portfolio['github_url'])}' target='_blank' style='color:#93C5FD; margin-right:1rem;'>GitHub Profile ↗</a>"
        if portfolio.get("portfolio_url"):
            links_html += f"<a href='{esc(portfolio['portfolio_url'])}' target='_blank' style='color:#93C5FD;'>External Portfolio ↗</a>"

        st.markdown(
            f"""
            <div class="mc-portfolio-banner">
                <div style="font-size:0.76rem; text-transform:uppercase; letter-spacing:0.06em; color:#93C5FD; font-weight:700;">
                    MicroCareer Verified Portfolio
                </div>
                <div style="font-size:1.75rem; font-weight:800; margin:0.2rem 0;">{esc(portfolio['full_name'])}</div>
                <div style="color:#CBD5E1; font-size:0.95rem; margin-bottom:0.5rem;">
                    {esc(portfolio['course'])} &nbsp;•&nbsp; {esc(portfolio['college'])} ({esc(portfolio['academic_year'])})
                </div>
                <div style="color:#E2E8F0; font-size:0.9rem; margin-bottom:0.5rem;">{esc(portfolio.get('about_me', ''))}</div>
                <div>{links_html}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Skills Section: Strictly separate Assessed vs Self-Reported
    st.markdown("### Demonstrated & Reported Skills")
    s1, s2 = st.columns(2)
    with s1:
        st.markdown("**Assessed Skills (Verified in Approved Projects)**")
        if portfolio["assessed_skills"]:
            html_sk = "".join(
                f"<span class='mc-badge mc-badge-green'>{esc(s['name'])} • {esc(s['proficiency'])} ({s['verified_project_count']} project)</span>"
                for s in portfolio["assessed_skills"]
            )
            st.markdown(html_sk, unsafe_allow_html=True)
        else:
            st.caption("No assessed skills yet—complete and receive approval on a project to verify skills.")
    with s2:
        st.markdown("**Self-Reported Skills**")
        if portfolio["self_reported_skills"]:
            html_sr = "".join(
                f"<span class='mc-badge mc-badge-slate'>{esc(s['name'])} • {esc(s['proficiency'])}</span>"
                for s in portfolio["self_reported_skills"]
            )
            st.markdown(html_sr, unsafe_allow_html=True)
        else:
            st.caption("No additional self-reported skills listed.")

    st.markdown("<div class='mc-divider'></div>", unsafe_allow_html=True)
    st.markdown(f"### Completed & Approved Projects ({len(portfolio['items'])})")

    if not portfolio["items"]:
        if is_public_view:
            st.info("This student has not published completed projects to their portfolio yet.")
        else:
            render_empty_state(
                "Your portfolio is waiting for its first approved project",
                "Complete a real-business or AI practice project in your Task Workspace and receive approval to showcase it here.",
                cta_label="Open Task Workspace",
                cta_page="submissions",
            )
        return

    for item in portfolio["items"]:
        comp_date = item["completed_at"].strftime("%Y-%m-%d") if item["completed_at"] else ""
        skills_badges = "".join(
            f"<span class='mc-badge mc-badge-blue'>{esc(sk)}</span>" for sk in item["skills_demonstrated"]
        )
        links = []
        if item.get("github_url"):
            links.append(f"<a href='{esc(item['github_url'])}' target='_blank'>GitHub Repository ↗</a>")
        if item.get("demo_url"):
            links.append(f"<a href='{esc(item['demo_url'])}' target='_blank'>Live Demo ↗</a>")
        links_str = " &nbsp;|&nbsp; ".join(links)

        st.markdown(
            f"""
            <div class="mc-card">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:0.5rem;">
                    <div>
                        <span class="mc-badge mc-badge-green">Approved • {esc(item['overall_score'])} / 5.0</span>
                        <span class="mc-badge mc-badge-navy">{esc(item['difficulty'])}</span>
                        <span class="mc-badge mc-badge-slate">{esc(item['project_type'])}</span>
                    </div>
                    <div style="font-size:0.82rem; color:#64748B;">Completed: {esc(comp_date)}</div>
                </div>
                <div style="font-size:1.18rem; font-weight:800; color:#14213D; margin:0.45rem 0 0.2rem 0;">{esc(item['title'])}</div>
                <div style="font-size:0.84rem; color:#64748B; margin-bottom:0.5rem;">
                    Provider: {esc(item['provider'])} &nbsp;|&nbsp; Category: {esc(item['category'])}
                </div>
                <div style="font-size:0.93rem; color:#334155; line-height:1.55; margin-bottom:0.6rem;">
                    {esc(item['summary'])}
                </div>
                <div style="margin-bottom:0.55rem;">{skills_badges}</div>
                <div style="background:#F8FAFC; border-left:3px solid #2563EB; padding:0.65rem 0.85rem; border-radius:6px; font-size:0.88rem; color:#334155;">
                    <strong>Reviewer Feedback:</strong> {esc(item['feedback_excerpt'] or 'Approved deliverable.')}
                </div>
                <div style="margin-top:0.65rem; font-size:0.88rem; font-weight:600;">{links_str}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_public_portfolio(slug: str) -> None:
    """Render a publicly shared student portfolio via ?portfolio=<slug>."""
    render_public_navbar()
    portfolio = get_public_portfolio_by_slug(slug)
    if not portfolio:
        render_empty_state(
            "Portfolio Not Found or Set to Private",
            "This MicroCareer portfolio link is either invalid or the student has set their portfolio visibility to Private.",
            cta_label="Return to MicroCareer Home",
            cta_page="landing",
        )
        return
    _render_portfolio_content(portfolio, is_public_view=True)


def render() -> None:
    """Render the authenticated student's Portfolio dashboard."""
    user_id = st.session_state.get("user_id")
    if st.session_state.get("user_role") != "student" or not user_id:
        st.error("Access denied. Student account required.")
        return

    portfolio = get_student_portfolio_by_user(user_id)
    if not portfolio:
        st.error("Portfolio could not be loaded.")
        return

    render_page_header(
        "My Feedback-Backed Portfolio",
        "Showcase verified project deliverables, evaluation scores, and reviewer feedback to recruiters.",
        badge="Portfolio",
    )

    visibility = "Public (Shareable)" if portfolio["portfolio_public"] else "Private (Only visible to you)"
    st.info(
        f"**Visibility:** {visibility}  |  "
        f"**Shareable Link Query:** `?portfolio={portfolio['portfolio_slug']}`  "
        "(Toggle privacy anytime in Profile & Skills; private contact details like your email are never exposed publicly.)"
    )

    c_btn1, c_btn2 = st.columns([1.3, 2.7])
    with c_btn1:
        if st.button("Preview Public Recruiter View", type="secondary", use_container_width=True):
            st.session_state["preview_public_slug"] = portfolio["portfolio_slug"]
            navigate_to("public_portfolio_preview")

    _render_portfolio_content(portfolio, is_public_view=False)
