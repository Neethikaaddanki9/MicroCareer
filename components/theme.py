"""Styling, HTML escaping, brand assets, and reusable UI helpers."""

from __future__ import annotations

import base64
import html
from pathlib import Path
from typing import Optional

import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
CSS_PATH = BASE_DIR / "assets" / "styles.css"
LOGO_PATH = BASE_DIR / "assets" / "logo.png"


def esc(value: object) -> str:
    """Safely HTML-escape any dynamic text rendered inside custom HTML blocks."""
    return html.escape("" if value is None else str(value))


def inject_css() -> None:
    """Load the MicroCareer CSS stylesheet into the active Streamlit page."""
    if CSS_PATH.exists():
        css = CSS_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def get_logo_base64() -> Optional[str]:
    """Return base64-encoded PNG data URI for the MicroCareer logo."""
    if LOGO_PATH.exists():
        data = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
        return f"data:image/png;base64,{data}"
    return None


def navigate_to(page_key: str) -> None:
    """Switch the active routed page in session state and rerun."""
    st.session_state["current_page"] = page_key
    st.rerun()


def render_page_header(title: str, subtitle: str = "", badge: str = "") -> None:
    """Render a clean, consistent page header across all dashboards."""
    badge_html = (
        f"<span class='mc-badge mc-badge-blue' style='margin-bottom:0.5rem;'>{esc(badge)}</span><br/>"
        if badge
        else ""
    )
    sub_html = f"<div class='mc-section-subtitle'>{esc(subtitle)}</div>" if subtitle else ""
    st.markdown(
        f"""
        <div style="margin-bottom:1.25rem;">
            {badge_html}
            <div class="mc-section-title">{esc(title)}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state(title: str, description: str, cta_label: str = "", cta_page: str = "") -> None:
    """Render an informative empty state card with optional action button."""
    st.markdown(
        f"""
        <div class="mc-card" style="text-align:center; padding:2.2rem 1.5rem; border-style:dashed;">
            <div style="font-size:1.1rem; font-weight:700; color:#14213D; margin-bottom:0.4rem;">{esc(title)}</div>
            <div style="color:#64748B; font-size:0.92rem; max-width:520px; margin:0 auto;">{esc(description)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if cta_label and cta_page:
        col1, col2, col3 = st.columns([1.2, 1, 1.2])
        with col2:
            if st.button(cta_label, type="primary", use_container_width=True, key=f"empty_cta_{cta_page}_{title[:12]}"):
                navigate_to(cta_page)


def status_badge_html(status: str) -> str:
    """Return a styled HTML status pill for applications, submissions, and moderation."""
    s = (status or "").strip()
    mapping = {
        "open": "mc-badge-green",
        "approved": "mc-badge-green",
        "Approved": "mc-badge-green",
        "Accepted": "mc-badge-green",
        "Paid": "mc-badge-green",
        "assessed": "mc-badge-green",
        "Real-Business": "mc-badge-navy",
        "AI-Practice": "mc-badge-blue",
        "Practice Only": "mc-badge-blue",
        "Under Review": "mc-badge-blue",
        "Submitted": "mc-badge-blue",
        "In Progress": "mc-badge-blue",
        "Volunteer": "mc-badge-slate",
        "Applied": "mc-badge-amber",
        "pending": "mc-badge-amber",
        "pending_approval": "mc-badge-amber",
        "Revision Requested": "mc-badge-amber",
        "Not Started": "mc-badge-slate",
        "draft": "mc-badge-slate",
        "self_reported": "mc-badge-slate",
        "Rejected": "mc-badge-red",
        "rejected": "mc-badge-red",
        "closed": "mc-badge-slate",
        "Withdrawn": "mc-badge-slate",
    }
    cls = mapping.get(s, "mc-badge-slate")
    return f"<span class='mc-badge {cls}'>{esc(s)}</span>"
