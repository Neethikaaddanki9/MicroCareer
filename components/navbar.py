"""Top navigation bar component for public and landing views."""

from __future__ import annotations

import streamlit as st

from components.theme import get_logo_base64, navigate_to


def render_public_navbar() -> None:
    """Render the responsive public header navigation bar clearly below Streamlit's toolbar."""
    logo_uri = get_logo_base64()
    logo_img = (
        f"<img src='{logo_uri}' class='mc-brand-logo' alt='MicroCareer Logo'/>"
        if logo_uri
        else ""
    )

    current = st.session_state.get("current_page", "landing")

    with st.container(key="mc_navbar_shell"):
        col_brand, col_nav1, col_nav2, col_nav3, col_nav4, col_login, col_start = st.columns(
            [2.45, 0.78, 1.38, 1.18, 0.78, 0.82, 1.15], vertical_alignment="center"
        )

        with col_brand:
            st.markdown(
                f"""
                <div class="mc-brand-wrap">
                    {logo_img}
                    <div>
                        <div class="mc-brand-title">MicroCareer</div>
                        <div class="mc-brand-tagline">Build Experience Before Graduation</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_nav1:
            if st.button(
                "Home",
                use_container_width=True,
                key="nav_home",
                type="primary" if current == "landing" else "secondary",
            ):
                st.session_state["landing_section"] = "top"
                navigate_to("landing")

        with col_nav2:
            if st.button(
                "Explore Projects",
                use_container_width=True,
                key="nav_explore",
                type="primary" if current == "explore_projects" else "secondary",
            ):
                navigate_to("explore_projects")

        with col_nav3:
            if st.button("How It Works", use_container_width=True, key="nav_how"):
                st.session_state["landing_section"] = "how_it_works"
                navigate_to("landing")

        with col_nav4:
            if st.button("About", use_container_width=True, key="nav_about"):
                st.session_state["landing_section"] = "about"
                navigate_to("landing")

        with col_login:
            if st.button(
                "Login",
                use_container_width=True,
                key="nav_login",
                type="primary" if current == "login" else "secondary",
            ):
                navigate_to("login")

        with col_start:
            if st.button("Get Started", use_container_width=True, key="nav_register", type="primary"):
                navigate_to("register")
