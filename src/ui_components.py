"""
Reusable Enterprise UI Components & Lucide-Style SVG Icon Library (`src/ui_components.py`).

Provides zero-dependency, consistent UI primitives built on `src/ui_theme.py`:
- `lucide_icon(name, size, color)`: Uniform 1.75px-stroke Lucide-style inline SVG icons.
- `render_kpi_card(...)` / `render_kpi_row(...)`: Restrained white KPI summary cards.
- `render_section_header(...)`: Clean bordered section dividers with icon and metadata.
- `render_progress_bar(...)`: Semantic horizontal progress bar with tabular percentage.
- `render_empty_state(...)`: Centered dashed empty-state card with actionable guidance.
- `render_alert_banner(...)`: Severity-coded left-accent alert cards (`high`, `medium`, `low`, `info`).
- `render_team_card(...)`: Structured Top/Middle/Bottom team monitoring card with Open action.
"""

from __future__ import annotations

import html
from typing import Any, Callable, Dict, List, Optional

import streamlit as st

from src.analytics import TeamEvaluationSummary
from src.ui_theme import COLORS, render_health_pill


# Uniform Lucide-style 24x24 SVG paths (stroke-width 1.8, round linecap/linejoin)
_LUCIDE_PATHS: Dict[str, str] = {
    "layout-grid": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "check-square": '<polyline points="9 11 12 14 22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>',
    "git-branch": '<line x1="6" y1="3" x2="6" y2="15"/><circle cx="18" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M18 9a9 9 0 0 1-9 9"/>',
    "folder-code": '<path d="M4 20h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.93a2 2 0 0 1-1.66-.9l-.82-1.2A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13c0 1.1.9 2 2 2Z"/><path d="m10 10.5-2 2 2 2"/><path d="m14 10.5 2 2-2 2"/>',
    "clipboard-check": '<rect x="8" y="2" width="8" height="4" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="m9 14 2 2 4-4"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>',
    "book-open": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
    "alert-triangle": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    "trending-up": '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
    "shield-check": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>',
    "award": '<circle cx="12" cy="8" r="6"/><path d="M15.477 12.89 17 22l-5-3-5 3 1.523-9.11"/>',
    "file-text": '<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>',
    "activity": '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
    "layers": '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
    "info": '<circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>',
}


def lucide_icon(name: str, size: int = 16, color: str = "currentColor") -> str:
    """Return an inline SVG Lucide-style icon string."""
    paths = _LUCIDE_PATHS.get(name, _LUCIDE_PATHS["info"])
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{size}' height='{size}' "
        f"viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='1.85' "
        f"stroke-linecap='round' stroke-linejoin='round' style='flex-shrink:0;'>"
        f"{paths}</svg>"
    )


def _tone_palette(tone: str) -> tuple[str, str]:
    """Return `(icon_bg, icon_fg)` for a semantic tone."""
    tones = {
        "primary": (COLORS["accent_soft"], COLORS["accent_primary"]),
        "success": (COLORS["success_bg"], COLORS["success"]),
        "warning": (COLORS["warning_bg"], COLORS["warning"]),
        "error": (COLORS["error_bg"], COLORS["error"]),
        "info": (COLORS["info_bg"], COLORS["info"]),
        "neutral": (COLORS["bg_subtle"], COLORS["text_secondary"]),
    }
    return tones.get(tone, tones["primary"])


def render_kpi_card(
    label: str,
    value: str,
    context: str = "",
    icon: str = "activity",
    tone: str = "primary",
) -> None:
    """Render a single enterprise KPI card."""
    icon_bg, icon_fg = _tone_palette(tone)
    safe_label = html.escape(str(label))
    safe_value = html.escape(str(value))
    safe_ctx = html.escape(str(context)) if context else ""
    ctx_html = f"<div class='pbl-kpi-sub'>{safe_ctx}</div>" if safe_ctx else ""
    st.markdown(
        f"<div class='pbl-kpi-card'>"
        f"  <div class='pbl-kpi-top'>"
        f"    <span class='pbl-kpi-label'>{safe_label}</span>"
        f"    <span class='pbl-kpi-icon' style='background:{icon_bg};'>"
        f"      {lucide_icon(icon, size=15, color=icon_fg)}"
        f"    </span>"
        f"  </div>"
        f"  <div class='pbl-kpi-value'>{safe_value}</div>"
        f"  {ctx_html}"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_kpi_row(items: List[Dict[str, Any]]) -> None:
    """Render a balanced horizontal row of KPI cards."""
    if not items:
        return
    cols = st.columns(len(items))
    for col, item in zip(cols, items):
        with col:
            render_kpi_card(
                label=item.get("label", ""),
                value=str(item.get("value", "")),
                context=item.get("context", ""),
                icon=item.get("icon", "activity"),
                tone=item.get("tone", "primary"),
            )


def render_section_header(title: str, icon: Optional[str] = None, meta: str = "") -> None:
    """Render a crisp, bordered section heading with optional icon and right-hand metadata."""
    icon_html = lucide_icon(icon, size=16, color=COLORS["accent_primary"]) if icon else ""
    safe_title = html.escape(title)
    safe_meta = f"<span class='pbl-section-meta'>{html.escape(meta)}</span>" if meta else ""
    st.markdown(
        f"<div class='pbl-section-header'>"
        f"  <div class='pbl-section-title'>{icon_html}<span>{safe_title}</span></div>"
        f"  {safe_meta}"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_progress_bar(label: str, pct: float, tone: str = "primary") -> None:
    """Render a sleek horizontal progress bar with label and tabular percentage."""
    clamped = max(0.0, min(100.0, float(pct)))
    fill_map = {
        "primary": COLORS["accent_primary"],
        "success": COLORS["success"],
        "warning": COLORS["warning"],
        "error": COLORS["error"],
        "neutral": "#94A3B8",
    }
    fill_color = fill_map.get(tone, COLORS["accent_primary"])
    safe_label = html.escape(label)
    st.markdown(
        f"<div class='pbl-prog-wrap'>"
        f"  <div class='pbl-prog-meta'>"
        f"    <span>{safe_label}</span>"
        f"    <strong style='color:#172033;'>{clamped:.1f}%</strong>"
        f"  </div>"
        f"  <div class='pbl-prog-track'>"
        f"    <div class='pbl-prog-fill' style='width:{clamped:.1f}%;background:{fill_color};'></div>"
        f"  </div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_empty_state(title: str, description: str, icon: str = "layers") -> None:
    """Render a clean, professional empty state panel."""
    st.markdown(
        f"<div class='pbl-empty-state'>"
        f"  <div class='pbl-empty-icon'>{lucide_icon(icon, size=20, color=COLORS['accent_primary'])}</div>"
        f"  <div class='pbl-empty-title'>{html.escape(title)}</div>"
        f"  <div class='pbl-empty-desc'>{html.escape(description)}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_alert_banner(severity: str, category: str, message: str, team_label: str = "") -> None:
    """Render a severity-coded enterprise alert card with left accent border."""
    sev = (severity or "low").strip().lower()
    if sev == "high":
        accent, icon_bg, badge = COLORS["error"], COLORS["error_bg"], "Critical"
    elif sev == "medium":
        accent, icon_bg, badge = COLORS["warning"], COLORS["warning_bg"], "Warning"
    elif sev == "info":
        accent, icon_bg, badge = COLORS["info"], COLORS["info_bg"], "Info"
    else:
        accent, icon_bg, badge = "#64748B", COLORS["bg_subtle"], "Notice"

    prefix = f"{html.escape(team_label)} · " if team_label else ""
    st.markdown(
        f"<div class='pbl-alert-card' style='border-left-color:{accent};'>"
        f"  <span class='pbl-kpi-icon' style='background:{icon_bg};margin-top:1px;'>"
        f"    {lucide_icon('alert-triangle' if sev in ('high', 'medium') else 'info', size=15, color=accent)}"
        f"  </span>"
        f"  <div style='flex:1;min-width:0;'>"
        f"    <div class='pbl-alert-title'>{prefix}{html.escape(category)} "
        f"      <span style='font-size:0.7rem;font-weight:600;color:{accent};margin-left:0.35rem;text-transform:uppercase;'>{badge}</span>"
        f"    </div>"
        f"    <div class='pbl-alert-body'>{html.escape(message)}</div>"
        f"  </div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_team_card(
    repo_name: str,
    ev: TeamEvaluationSummary,
    on_open_callback: Optional[Callable[[str], None]] = None,
) -> None:
    """Render a structured Top / Middle / Bottom enterprise team monitoring card."""
    with st.container(border=True):
        # Top: Team identification + Health pill
        project_title = (
            ev.metadata.project_title
            if ev.metadata and ev.metadata.project_title
            else f"{ev.display_team_name} Project"
        )
        domain_label = (
            ev.metadata.domain
            if ev.metadata and ev.metadata.domain
            else "General Engineering & Innovation"
        )
        st.markdown(
            f"<div style='display:flex;align-items:flex-start;justify-content:space-between;gap:0.75rem;margin-bottom:0.4rem;'>"
            f"  <div style='min-width:0;'>"
            f"    <div style='font-size:0.72rem;font-weight:600;color:#4F46E5;letter-spacing:0.04em;text-transform:uppercase;'>"
            f"      {html.escape(repo_name)}</div>"
            f"    <div style='font-size:1.05rem;font-weight:700;color:#172033;line-height:1.25;'>"
            f"      {html.escape(ev.display_team_name)}</div>"
            f"  </div>"
            f"  <div>{render_health_pill(ev.health_status)}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

        # Middle: Project Title & Domain
        st.markdown(
            f"<div style='margin-bottom:0.6rem;'>"
            f"  <div style='font-size:0.86rem;font-weight:500;color:#172033;line-height:1.35;'>{html.escape(project_title)}</div>"
            f"  <div style='font-size:0.77rem;color:#64748B;margin-top:2px;'>{html.escape(domain_label)}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

        if not ev.snapshot.accessible:
            render_alert_banner("high", "Repository Unavailable", ev.snapshot.error_message or "Unable to reach repository.")
            return

        # Bottom: Verified & Reported progress + compact stats + View Team action
        prog_tone = (
            "success"
            if ev.verified_progress_pct >= 70
            else ("primary" if ev.verified_progress_pct >= 30 else "warning")
        )
        render_progress_bar("Verified Progress", ev.verified_progress_pct, tone=prog_tone)

        commit_age = (
            f"{ev.days_since_last_commit}d ago"
            if ev.days_since_last_commit is not None
            else "N/A"
        )
        phase_str = ev.progress.current_phase if ev.progress else "Not Reported"

        st.markdown(
            f"<div style='display:grid;grid-template-columns:repeat(3,1fr);gap:0.5rem;"
            f"padding:0.55rem 0.7rem;background:#F7F8FA;border:1px solid #E5E7EB;border-radius:8px;margin-bottom:0.65rem;'>"
            f"  <div><div style='font-size:0.69rem;color:#64748B;text-transform:uppercase;font-weight:600;'>Reported</div>"
            f"       <div style='font-size:0.9rem;font-weight:700;color:#172033;font-variant-numeric:tabular-nums;'>{ev.reported_progress_pct:.0f}%</div></div>"
            f"  <div><div style='font-size:0.69rem;color:#64748B;text-transform:uppercase;font-weight:600;'>Tasks Done</div>"
            f"       <div style='font-size:0.9rem;font-weight:700;color:#172033;font-variant-numeric:tabular-nums;'>{ev.completed_tasks}/{ev.total_tasks}</div></div>"
            f"  <div><div style='font-size:0.69rem;color:#64748B;text-transform:uppercase;font-weight:600;'>Last Commit</div>"
            f"       <div style='font-size:0.9rem;font-weight:700;color:#172033;font-variant-numeric:tabular-nums;'>{commit_age}</div></div>"
            f"</div>",
            unsafe_allow_html=True,
        )

        f_col1, f_col2 = st.columns([1.6, 1])
        with f_col1:
            st.caption(f"Phase: **{phase_str}** · {len(ev.members)} members")
        with f_col2:
            if st.button(
                "View Team →",
                key=f"open_ws_{repo_name}",
                use_container_width=True,
            ):
                if on_open_callback:
                    on_open_callback(repo_name)
