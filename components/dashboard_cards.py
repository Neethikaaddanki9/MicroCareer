"""Reusable KPI and summary card components for MicroCareer dashboards."""

from __future__ import annotations

from typing import Optional

import streamlit as st

from components.theme import esc


def render_metric_card(
    label: str,
    value: object,
    subtitle: str = "",
    accent_color: str = "#2563EB",
) -> None:
    """Render a clean SaaS metric card with optional accent stripe."""
    sub_html = f"<div class='mc-metric-sub'>{esc(subtitle)}</div>" if subtitle else ""
    st.markdown(
        f"""
        <div class="mc-metric-card" style="border-top-color:{esc(accent_color)};">
            <div class="mc-metric-label">{esc(label)}</div>
            <div class="mc-metric-value">{esc(value)}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_info_card(title: str, body: str, badge: Optional[str] = None) -> None:
    """Render a structured white card with title and body text."""
    badge_html = f"<span class='mc-badge mc-badge-blue'>{esc(badge)}</span>" if badge else ""
    st.markdown(
        f"""
        <div class="mc-card">
            {badge_html}
            <div style="font-size:1.05rem; font-weight:700; color:#14213D; margin:0.25rem 0 0.45rem 0;">{esc(title)}</div>
            <div style="color:#475569; font-size:0.92rem; line-height:1.55;">{esc(body)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
