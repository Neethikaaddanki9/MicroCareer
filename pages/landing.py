"""Public MicroCareer landing page with all 9 informational and interactive sections."""

from __future__ import annotations

import streamlit as st

from components.dashboard_cards import render_info_card
from components.navbar import render_public_navbar
from components.theme import esc, navigate_to
from database.initialize import PROJECT_CATEGORIES


def render() -> None:
    """Render the public MicroCareer homepage."""
    render_public_navbar()

    # Hero Section
    st.markdown(
        """
        <div class="mc-hero">
            <div class="mc-hero-kicker">Career-Tech &nbsp;|&nbsp; Artificial Intelligence + Data Science</div>
            <h1>Your First Experience Starts Here.</h1>
            <p>
                Discover real-world projects, prove your skills and build your professional
                portfolio before graduation. Connect with startups, mentors, and AI-guided
                practice projects built for college students.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cta1, cta2, _ = st.columns([1.15, 1.25, 2.6])
    with cta1:
        if st.button("Get Started", type="primary", use_container_width=True, key="hero_get_started"):
            navigate_to("register")
    with cta2:
        if st.button("Explore Projects", type="secondary", use_container_width=True, key="hero_explore"):
            navigate_to("explore_projects")

    st.markdown("<div class='mc-divider'></div>", unsafe_allow_html=True)

    # 1. How MicroCareer Works
    st.markdown("<div id='how-it-works'></div>", unsafe_allow_html=True)
    st.markdown("<div class='mc-section-title'>How MicroCareer Works</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='mc-section-subtitle'>A simple 4-step workflow from classroom theory to feedback-backed portfolio evidence.</div>",
        unsafe_allow_html=True,
    )
    s_cols = st.columns(4)
    steps = [
        ("1. Build Your Skill Profile", "List your college coursework, current skills, proficiency levels, interests, and weekly availability."),
        ("2. Get AI-Matched Projects", "Our TF-IDF + skill-scoring engine matches you with beginner-friendly real business and practice projects."),
        ("3. Complete & Submit Tasks", "Work inside a guided project workspace, submit GitHub repos, live demos, or files, and iterate on feedback."),
        ("4. Grow Your Verified Portfolio", "Receive structured rubric evaluations and publish completed work to a shareable recruiter-ready portfolio."),
    ]
    for col, (title, desc) in zip(s_cols, steps):
        with col:
            render_info_card(title, desc, badge="Step")

    st.markdown("<div class='mc-divider'></div>", unsafe_allow_html=True)

    # 2. Why Students Need Practical Experience
    st.markdown("<div class='mc-section-title'>Why Students Need Practical Experience</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='mc-section-subtitle'>Bridging the gap between theoretical coursework and employer expectations.</div>",
        unsafe_allow_html=True,
    )
    w1, w2 = st.columns(2)
    with w1:
        render_info_card(
            "The Experience Paradox",
            "Many entry-level roles and internships ask for prior project experience before giving students their first opportunity. Classroom assignments alone rarely show how a student solves open-ended real-world tasks.",
            badge="Challenge",
        )
    with w2:
        render_info_card(
            "Micro-Projects That Fit College Schedules",
            "Short, 1–4 week scoped deliverables let students demonstrate Python, Data Analysis, SQL, Web Development, or Design skills without dropping classes—and earn mentor feedback along the way.",
            badge="MicroCareer Solution",
        )

    st.markdown("<div class='mc-divider'></div>", unsafe_allow_html=True)

    # 3. Explore Project Categories
    st.markdown("<div class='mc-section-title'>Explore Project Categories</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='mc-section-subtitle'>Discover short, skill-based projects across core technology and business tracks.</div>",
        unsafe_allow_html=True,
    )
    cat_descriptions = {
        "Data Science & Analytics": "Clean datasets, analyse trends with Python/Pandas/SQL, and build clear visual reports.",
        "Software & Web Development": "Build responsive web pages, CLI utilities, APIs, and interactive Streamlit tools.",
        "Artificial Intelligence & ML": "Train interpretable Scikit-learn baselines, evaluate models, and document findings.",
        "UI/UX & Graphic Design": "Design mobile onboarding flows, Figma wireframes, and cohesive visual brand kits.",
        "Business & Excel Operations": "Clean spreadsheets, build Pivot KPI dashboards, and streamline operational data.",
        "Content & Digital Marketing": "Audit SEO funnels, analyse campaign metrics, and craft clear product messaging.",
    }
    cat_cols = st.columns(3)
    for idx, cat in enumerate(PROJECT_CATEGORIES):
        with cat_cols[idx % 3]:
            render_info_card(cat, cat_descriptions.get(cat, "Hands-on student-friendly micro-projects."), badge="Category")
            if st.button(f"Browse {cat.split('&')[0].strip()}", key=f"land_cat_{idx}", use_container_width=True):
                st.session_state["explore_category_preset"] = cat
                navigate_to("explore_projects")

    st.markdown("<div class='mc-divider'></div>", unsafe_allow_html=True)

    # 4. How AI Matching Works
    st.markdown("<div class='mc-section-title'>How AI Matching Works</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='mc-section-subtitle'>Transparent, explainable skill matching powered by TF-IDF similarity and rule-based scoring—never random numbers.</div>",
        unsafe_allow_html=True,
    )
    ai1, ai2 = st.columns([1.3, 1.0])
    with ai1:
        render_info_card(
            "Explainable Match Breakdown",
            "MicroCareer evaluates: (1) Overlap between your skills and project requirements, (2) Proficiency compatibility vs project difficulty, (3) Scikit-learn TF-IDF cosine similarity across interests and descriptions, and (4) Category & weekly availability alignment.",
            badge="AI Matching Engine",
        )
    with ai2:
        st.markdown(
            """
            <div class="mc-card" style="border-left:4px solid #2563EB;">
                <span class="mc-badge mc-badge-amber">Illustrative Match Example</span>
                <div style="font-weight:800; color:#14213D; font-size:1.02rem; margin:0.35rem 0;">Student Performance Data Analysis</div>
                <div style="font-size:0.86rem; color:#475569; margin-bottom:0.45rem;">
                    <strong>Student skills:</strong> Python, Pandas, Excel<br/>
                    <strong>Matched skills:</strong> Python, Pandas &nbsp;|&nbsp; <strong>Missing:</strong> Data Visualisation
                </div>
                <span class="mc-match-pill mc-match-high">Sample Score: 85% (Illustrative)</span>
                <div style="font-size:0.83rem; color:#1D4ED8; margin-top:0.5rem;">
                    Recommendation: Learn basic Matplotlib to improve your suitability.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div class='mc-divider'></div>", unsafe_allow_html=True)

    # 5 & 6. Benefits for Students & Employers
    b1, b2 = st.columns(2)
    with b1:
        st.markdown("<div class='mc-section-title'>Benefits for Students</div>", unsafe_allow_html=True)
        render_info_card(
            "Practice + Real Experience + Verified Evidence",
            "• Never get stuck waiting: generate AI practice projects on demand when client seats are full.\n"
            "• Keep self-reported skills distinct from mentor-assessed skills.\n"
            "• Build a public, privacy-safe portfolio link with rubric scores and repository links.",
            badge="For Students",
        )
    with b2:
        st.markdown("<div class='mc-section-title'>Benefits for Employers & Mentors</div>", unsafe_allow_html=True)
        render_info_card(
            "Scoped Deliverables & Rising Talent Discovery",
            "• Post focused 1–4 week tasks without full-time internship overhead.\n"
            "• Review applicants with clear skill proficiency & assessed project counts.\n"
            "• Evaluate deliverables using a transparent 4-dimension rubric and request revisions easily.",
            badge="For Employers",
        )

    st.markdown("<div class='mc-divider'></div>", unsafe_allow_html=True)

    # 7. Student Success & Portfolio Section (Sample Labelled)
    st.markdown("<div class='mc-section-title'>Sample Portfolio Showcase</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='mc-section-subtitle'>Clearly labelled sample output demonstrating how approved deliverables appear on a student's public MicroCareer portfolio.</div>",
        unsafe_allow_html=True,
    )
    p1, p2 = st.columns(2)
    with p1:
        st.markdown(
            """
            <div class="mc-card">
                <span class="mc-badge mc-badge-amber">Sample Portfolio Entry</span>
                <span class="mc-badge mc-badge-green">Approved • 4.5 / 5.0</span>
                <div style="font-weight:800; color:#14213D; font-size:1.05rem; margin-top:0.35rem;">Campus Store 6-Month Sales & Category Trend Analysis</div>
                <div style="font-size:0.84rem; color:#64748B; margin:0.25rem 0 0.5rem 0;">Assessed Skills: Python, Pandas, Data Visualisation</div>
                <div style="font-size:0.9rem; color:#334155;">"Strong Pandas aggregation logic and clear chart titles. Handling of missing category labels was well documented."</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with p2:
        st.markdown(
            """
            <div class="mc-card">
                <span class="mc-badge mc-badge-amber">Sample Portfolio Entry</span>
                <span class="mc-badge mc-badge-green">Approved • 4.5 / 5.0</span>
                <div style="font-weight:800; color:#14213D; font-size:1.05rem; margin-top:0.35rem;">Responsive Coding Bootcamp Registration Page</div>
                <div style="font-size:0.84rem; color:#64748B; margin:0.25rem 0 0.5rem 0;">Assessed Skills: HTML/CSS, Web Development</div>
                <div style="font-size:0.9rem; color:#334155;">"Very clean responsive spacing and thoughtful keyboard navigation on the registration form."</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div class='mc-divider'></div>", unsafe_allow_html=True)

    # 8. Frequently Asked Questions
    st.markdown("<div class='mc-section-title'>Frequently Asked Questions</div>", unsafe_allow_html=True)
    faqs = [
        ("Are all projects paid internships?", "No. MicroCareer hosts paid micro-projects, volunteer community projects, and AI-generated practice projects. Every listing clearly displays its payment status and type."),
        ("What if no real-business project matches my current level?", "You can use the AI Practice Studio anytime to generate structured beginner, intermediate, or advanced practice briefs tailored to your target skill and schedule."),
        ("How are self-reported skills different from assessed skills?", "Skills you add manually are labelled 'Self-Reported'. Skills only earn the 'Assessed' badge after a project submission using those skills is reviewed and approved."),
        ("Is the Career-Readiness Tracker an employment guarantee?", "No. It is a transparent learning progress indicator reflecting profile completeness, completed projects, assessed skills, and rubric feedback trends."),
    ]
    for q, a in faqs:
        with st.expander(q, expanded=False):
            st.write(a)

    # 9. Footer
    st.markdown("<div class='mc-divider'></div>", unsafe_allow_html=True)
    st.markdown(
        """
        <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:1rem; padding:0.75rem 0 1.5rem 0; color:#64748B; font-size:0.85rem;">
            <div>
                <strong style="color:#14213D;">MicroCareer</strong> — Build Experience Before Graduation.<br/>
                Career-Tech Platform &nbsp;|&nbsp; Artificial Intelligence + Data Science
            </div>
            <div>
                Platform Inquiries: <code>contact@microcareer.example</code><br/>
                Built with Python, Streamlit, SQLAlchemy &amp; Scikit-learn
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
