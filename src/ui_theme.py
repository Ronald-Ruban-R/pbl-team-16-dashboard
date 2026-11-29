"""
Enterprise SaaS Design System Tokens, Global CSS & Status Formatters (`src/ui_theme.py`).

Design Tokens:
- Main background:    #F7F8FA
- Sidebar background: #17243A
- Primary accent:     #4F46E5
- Secondary accent:   #6366F1
- Card background:    #FFFFFF
- Primary text:       #172033
- Secondary text:     #64748B
- Borders:            #E5E7EB
- Semantic colors:    Success #16A34A | Warning #D97706 | Error #DC2626 | Info #2563EB
"""

from __future__ import annotations

import html
from typing import Dict, Optional

import streamlit as st


# Centralized design tokens
COLORS: Dict[str, str] = {
    "bg_main": "#F7F8FA",
    "bg_sidebar": "#17243A",
    "bg_sidebar_hover": "#22334F",
    "bg_sidebar_active": "#4F46E5",
    "bg_card": "#FFFFFF",
    "bg_subtle": "#F1F5F9",
    "accent_primary": "#4F46E5",
    "accent_secondary": "#6366F1",
    "accent_soft": "#EEF2FF",
    "text_primary": "#172033",
    "text_secondary": "#64748B",
    "text_muted": "#94A3B8",
    "border": "#E5E7EB",
    "border_strong": "#CBD5E1",
    "success": "#16A34A",
    "success_bg": "#F0FDF4",
    "success_border": "#BBF7D0",
    "warning": "#D97706",
    "warning_bg": "#FFFBEB",
    "warning_border": "#FDE68A",
    "error": "#DC2626",
    "error_bg": "#FEF2F2",
    "error_border": "#FECACA",
    "info": "#2563EB",
    "info_bg": "#EFF6FF",
    "info_border": "#BFDBFE",
}


def format_health_badge(status: str) -> str:
    """Return a clean, emoji-free text status indicator for DataFrames."""
    s = (status or "Unknown").strip()
    mapping = {
        "On Track": "● On Track",
        "Needs Attention": "◐ Needs Attention",
        "At Risk": "▲ At Risk",
    }
    return mapping.get(s, f"○ {s}")


def format_task_status(status: str) -> str:
    """Return a consistent, scannable indicator for task and milestone statuses."""
    s = (status or "Not Started").strip()
    mapping = {
        "Completed": "● Completed",
        "In Progress": "◐ In Progress",
        "Not Started": "○ Not Started",
        "Blocked": "▲ Blocked",
        "Delayed": "▲ Delayed",
    }
    return mapping.get(s, f"○ {s}")


def format_bool_indicator(value: bool, true_label: str = "Verified", false_label: str = "Missing") -> str:
    """Return a uniform `✓` / `✕` indicator string for verification tables."""
    return f"✓ {true_label}" if value else f"✕ {false_label}"


def render_health_pill(status: str) -> str:
    """Return an HTML semantic status pill badge with icon + readable label."""
    s = (status or "Unknown").strip()
    palette = {
        "On Track": (COLORS["success_bg"], "#15803D", COLORS["success_border"], "●"),
        "Needs Attention": (COLORS["warning_bg"], "#B45309", COLORS["warning_border"], "◐"),
        "At Risk": (COLORS["error_bg"], "#B91C1C", COLORS["error_border"], "▲"),
    }
    bg, fg, border, dot = palette.get(s, (COLORS["bg_subtle"], "#475569", COLORS["border"], "○"))
    safe_s = html.escape(s)
    return (
        f"<span class='pbl-pill' style='background:{bg};color:{fg};border-color:{border};'>"
        f"<span class='pbl-pill-dot'>{dot}</span><span>{safe_s}</span></span>"
    )


def render_role_pill(role_value: str, dark_surface: bool = False) -> str:
    """Return an HTML pill badge indicating user role and access level."""
    r = (role_value or "student").strip().lower()
    if dark_surface:
        if r == "owner":
            bg, fg, border, label = "rgba(99,102,241,0.22)", "#C7D2FE", "rgba(129,140,248,0.45)", "Owner · Write Access"
        elif r == "mentor":
            bg, fg, border, label = "rgba(37,99,235,0.22)", "#BFDBFE", "rgba(96,165,250,0.45)", "Mentor · Review Access"
        else:
            bg, fg, border, label = "rgba(148,163,184,0.16)", "#CBD5E1", "rgba(148,163,184,0.32)", "Student · Read-Only"
    else:
        if r == "owner":
            bg, fg, border, label = COLORS["accent_soft"], COLORS["accent_primary"], "#C7D2FE", "Owner · Write Access"
        elif r == "mentor":
            bg, fg, border, label = COLORS["info_bg"], "#1D4ED8", COLORS["info_border"], "Mentor · Review Access"
        else:
            bg, fg, border, label = COLORS["bg_subtle"], "#475569", COLORS["border"], "Student · Read-Only"
    return (
        f"<span class='pbl-pill' style='background:{bg};color:{fg};border-color:{border};'>"
        f"{label}</span>"
    )


def render_page_header(
    title: str,
    subtitle: str,
    right_badge_html: Optional[str] = None,
    eyebrow: Optional[str] = None,
) -> None:
    """Render a consistent enterprise page header with optional eyebrow label and right-aligned status pill."""
    eyebrow_html = (
        f"<div class='pbl-page-eyebrow'>{html.escape(eyebrow)}</div>"
        if eyebrow
        else ""
    )
    safe_title = html.escape(title)
    if right_badge_html:
        st.markdown(
            f"<div class='pbl-page-header'>"
            f"  <div class='pbl-page-header-left'>"
            f"    {eyebrow_html}"
            f"    <h1 class='pbl-page-title'>{safe_title}</h1>"
            f"  </div>"
            f"  <div class='pbl-page-header-right'>{right_badge_html}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"<div class='pbl-page-header'>"
            f"  <div class='pbl-page-header-left'>"
            f"    {eyebrow_html}"
            f"    <h1 class='pbl-page-title'>{safe_title}</h1>"
            f"  </div>"
            f"</div>",
            unsafe_allow_html=True,
        )
    if subtitle:
        st.caption(subtitle)


def style_plotly_figure(fig, height: int = 340):
    """Apply clean, enterprise SaaS typography, light backgrounds, and subtle gridlines to Plotly charts."""
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
            size=12,
            color=COLORS["text_primary"],
        ),
        margin=dict(l=12, r=12, t=32, b=16),
        hoverlabel=dict(
            bgcolor="#17243A",
            font_color="#FFFFFF",
            font_size=12,
            bordercolor="#17243A",
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.03,
            xanchor="right",
            x=1,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=12, color=COLORS["text_secondary"]),
        ),
    )
    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        tickfont=dict(size=12, color=COLORS["text_secondary"]),
        title_font=dict(size=12, color=COLORS["text_secondary"]),
    )
    fig.update_yaxes(
        gridcolor="#E5E7EB",
        gridwidth=1,
        zeroline=False,
        tickfont=dict(size=12, color=COLORS["text_secondary"]),
        title_font=dict(size=12, color=COLORS["text_secondary"]),
    )
    return fig


def apply_clean_theme() -> None:
    """Inject centralized Enterprise SaaS CSS tokens, dark navy sidebar, cards, and responsive rules."""
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        :root {{
            --pbl-bg: {COLORS['bg_main']};
            --pbl-sidebar: {COLORS['bg_sidebar']};
            --pbl-sidebar-hover: {COLORS['bg_sidebar_hover']};
            --pbl-accent: {COLORS['accent_primary']};
            --pbl-accent-2: {COLORS['accent_secondary']};
            --pbl-accent-soft: {COLORS['accent_soft']};
            --pbl-card: {COLORS['bg_card']};
            --pbl-text: {COLORS['text_primary']};
            --pbl-text-sec: {COLORS['text_secondary']};
            --pbl-border: {COLORS['border']};
            --pbl-success: {COLORS['success']};
            --pbl-warning: {COLORS['warning']};
            --pbl-error: {COLORS['error']};
            --pbl-info: {COLORS['info']};
        }}

        /* Global Light Canvas & Inter Typography */
        html, body, [data-testid="stAppViewContainer"], .stApp {{
            background-color: var(--pbl-bg) !important;
            color: var(--pbl-text) !important;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
            -webkit-font-smoothing: antialiased;
        }}
        header[data-testid="stHeader"] {{
            background-color: rgba(247, 248, 250, 0.85) !important;
            backdrop-filter: blur(8px);
        }}

        /* Main Content Container */
        .block-container {{
            padding-top: 1.5rem !important;
            padding-bottom: 3rem !important;
            padding-left: 2.25rem !important;
            padding-right: 2.25rem !important;
            max-width: 1440px !important;
        }}

        /* Enterprise Dark Navy Sidebar (#17243A) */
        section[data-testid="stSidebar"] {{
            background-color: var(--pbl-sidebar) !important;
            border-right: 1px solid rgba(255, 255, 255, 0.08) !important;
            min-width: 260px !important;
            max-width: 276px !important;
        }}
        section[data-testid="stSidebar"] > div:first-child {{
            padding-top: 1rem !important;
            padding-left: 0.9rem !important;
            padding-right: 0.9rem !important;
        }}
        section[data-testid="stSidebar"] * {{
            color: #E2E8F0;
        }}
        section[data-testid="stSidebar"] hr {{
            border-color: rgba(255, 255, 255, 0.1) !important;
            margin: 0.75rem 0 !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{
            color: #94A3B8 !important;
            font-size: 0.75rem !important;
        }}
        section[data-testid="stSidebar"] code {{
            background-color: rgba(255, 255, 255, 0.08) !important;
            color: #C7D2FE !important;
            border-radius: 4px;
            padding: 0.1rem 0.35rem;
            font-size: 0.74rem;
        }}

        /* Sidebar Navigation Buttons (Default & Primary Active) */
        section[data-testid="stSidebar"] div.stButton > button {{
            background-color: transparent !important;
            color: #CBD5E1 !important;
            border: 1px solid transparent !important;
            border-radius: 8px !important;
            text-align: left !important;
            justify-content: flex-start !important;
            padding: 0.48rem 0.75rem !important;
            font-size: 0.85rem !important;
            font-weight: 500 !important;
            min-height: 36px !important;
            transition: background-color 0.15s ease, color 0.15s ease, border-color 0.15s ease !important;
            box-shadow: none !important;
        }}
        section[data-testid="stSidebar"] div.stButton > button:hover {{
            background-color: var(--pbl-sidebar-hover) !important;
            color: #FFFFFF !important;
            border-color: rgba(255, 255, 255, 0.08) !important;
            transform: none !important;
        }}
        section[data-testid="stSidebar"] div.stButton > button[kind="primary"] {{
            background-color: rgba(79, 70, 229, 0.28) !important;
            color: #FFFFFF !important;
            border: 1px solid rgba(99, 102, 241, 0.55) !important;
            border-left: 3px solid #6366F1 !important;
            font-weight: 600 !important;
        }}
        section[data-testid="stSidebar"] div.stButton > button[kind="primary"] p {{
            color: #FFFFFF !important;
        }}
        .pbl-nav-group-label {{
            font-size: 0.68rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #64748B !important;
            margin: 0.8rem 0 0.3rem 0.45rem;
        }}
        .pbl-brand-box {{
            display: flex;
            align-items: center;
            gap: 0.65rem;
            padding: 0.25rem 0.25rem 0.5rem 0.25rem;
        }}
        .pbl-brand-mark {{
            width: 34px;
            height: 34px;
            border-radius: 9px;
            background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            box-shadow: 0 2px 6px rgba(79, 70, 229, 0.35);
        }}
        .pbl-brand-title {{
            font-size: 0.96rem;
            font-weight: 700;
            color: #FFFFFF !important;
            line-height: 1.2;
            letter-spacing: -0.01em;
        }}
        .pbl-brand-sub {{
            font-size: 0.72rem;
            color: #94A3B8 !important;
            margin-top: 2px;
        }}

        /* Page & Section Typography */
        .pbl-page-header {{
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 1rem;
            margin-bottom: 0.25rem;
        }}
        .pbl-page-eyebrow {{
            font-size: 0.72rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            color: var(--pbl-accent);
            margin-bottom: 0.2rem;
        }}
        .pbl-page-title {{
            font-size: 1.65rem !important;
            font-weight: 700 !important;
            color: var(--pbl-text) !important;
            letter-spacing: -0.025em !important;
            margin: 0 !important;
            line-height: 1.2 !important;
        }}
        h2 {{
            font-size: 1.5rem !important;
            font-weight: 700 !important;
            letter-spacing: -0.02em;
            color: var(--pbl-text) !important;
        }}
        h3 {{
            font-size: 1.15rem !important;
            font-weight: 600 !important;
            color: var(--pbl-text) !important;
        }}
        h4 {{
            font-size: 0.98rem !important;
            font-weight: 600 !important;
            color: var(--pbl-text) !important;
            margin-top: 0.2rem !important;
            margin-bottom: 0.55rem !important;
        }}
        .pbl-section-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.75rem;
            margin: 1.1rem 0 0.65rem 0;
            padding-bottom: 0.45rem;
            border-bottom: 1px solid var(--pbl-border);
        }}
        .pbl-section-title {{
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            font-size: 1rem;
            font-weight: 600;
            color: var(--pbl-text);
            letter-spacing: -0.01em;
        }}
        .pbl-section-meta {{
            font-size: 0.78rem;
            color: var(--pbl-text-sec);
        }}

        /* Semantic Pills */
        .pbl-pill {{
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            padding: 0.22rem 0.68rem;
            border-radius: 999px;
            border: 1px solid transparent;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.01em;
            white-space: nowrap;
            line-height: 1.3;
        }}
        .pbl-pill-dot {{
            font-size: 0.65rem;
            line-height: 1;
        }}

        /* Reusable Enterprise KPI Cards */
        .pbl-kpi-card {{
            background: var(--pbl-card);
            border: 1px solid var(--pbl-border);
            border-radius: 12px;
            padding: 1rem 1.15rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
            transition: border-color 0.15s ease, box-shadow 0.15s ease;
            height: 100%;
        }}
        .pbl-kpi-card:hover {{
            border-color: #CBD5E1;
            box-shadow: 0 3px 10px rgba(15, 23, 42, 0.05);
        }}
        .pbl-kpi-top {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.55rem;
        }}
        .pbl-kpi-label {{
            font-size: 0.74rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: var(--pbl-text-sec);
        }}
        .pbl-kpi-icon {{
            width: 30px;
            height: 30px;
            border-radius: 8px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
        }}
        .pbl-kpi-value {{
            font-size: 1.55rem;
            font-weight: 700;
            color: var(--pbl-text);
            font-variant-numeric: tabular-nums;
            line-height: 1.2;
            letter-spacing: -0.02em;
        }}
        .pbl-kpi-sub {{
            font-size: 0.77rem;
            color: var(--pbl-text-sec);
            margin-top: 0.35rem;
            display: flex;
            align-items: center;
            gap: 0.35rem;
        }}

        /* Native st.metric Fallback Styling */
        div[data-testid="stMetric"] {{
            background-color: var(--pbl-card) !important;
            border: 1px solid var(--pbl-border) !important;
            border-radius: 12px !important;
            padding: 0.9rem 1.05rem !important;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
        }}
        div[data-testid="stMetricLabel"] {{
            font-size: 0.74rem !important;
            font-weight: 600 !important;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: var(--pbl-text-sec) !important;
        }}
        div[data-testid="stMetricValue"] {{
            font-size: 1.45rem !important;
            font-weight: 700 !important;
            color: var(--pbl-text) !important;
            font-variant-numeric: tabular-nums;
        }}

        /* Cards & Bordered Containers */
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: var(--pbl-card) !important;
            border: 1px solid var(--pbl-border) !important;
            border-radius: 12px !important;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
        }}

        /* Custom Progress Bar */
        .pbl-prog-wrap {{
            margin: 0.45rem 0 0.65rem 0;
        }}
        .pbl-prog-meta {{
            display: flex;
            justify-content: space-between;
            font-size: 0.76rem;
            color: var(--pbl-text-sec);
            margin-bottom: 0.25rem;
            font-variant-numeric: tabular-nums;
        }}
        .pbl-prog-track {{
            width: 100%;
            height: 7px;
            background: #E2E8F0;
            border-radius: 999px;
            overflow: hidden;
        }}
        .pbl-prog-fill {{
            height: 100%;
            border-radius: 999px;
            transition: width 0.25s ease;
        }}

        /* Alert Banners */
        .pbl-alert-card {{
            display: flex;
            align-items: flex-start;
            gap: 0.75rem;
            padding: 0.8rem 1rem;
            border-radius: 10px;
            border: 1px solid var(--pbl-border);
            border-left-width: 4px;
            background: var(--pbl-card);
            margin-bottom: 0.55rem;
        }}
        .pbl-alert-title {{
            font-size: 0.84rem;
            font-weight: 600;
            color: var(--pbl-text);
            margin-bottom: 0.15rem;
        }}
        .pbl-alert-body {{
            font-size: 0.81rem;
            color: var(--pbl-text-sec);
            line-height: 1.4;
        }}

        /* Empty State Panel */
        .pbl-empty-state {{
            background: var(--pbl-card);
            border: 1px dashed #CBD5E1;
            border-radius: 12px;
            padding: 2rem 1.5rem;
            text-align: center;
            margin: 0.5rem 0;
        }}
        .pbl-empty-icon {{
            width: 40px;
            height: 40px;
            border-radius: 10px;
            background: var(--pbl-accent-soft);
            color: var(--pbl-accent);
            display: inline-flex;
            align-items: center;
            justify-content: center;
            margin-bottom: 0.65rem;
        }}
        .pbl-empty-title {{
            font-size: 0.95rem;
            font-weight: 600;
            color: var(--pbl-text);
            margin-bottom: 0.25rem;
        }}
        .pbl-empty-desc {{
            font-size: 0.83rem;
            color: var(--pbl-text-sec);
            max-width: 520px;
            margin: 0 auto;
            line-height: 1.45;
        }}

        /* Tabs Bar */
        div[data-baseweb="tab-list"] {{
            gap: 0.3rem !important;
            border-bottom: 1px solid var(--pbl-border) !important;
            margin-top: 0.6rem !important;
            margin-bottom: 0.8rem !important;
            overflow-x: auto !important;
            scrollbar-width: thin;
        }}
        button[data-baseweb="tab"] {{
            font-size: 0.86rem !important;
            font-weight: 500 !important;
            color: var(--pbl-text-sec) !important;
            padding: 0.55rem 0.95rem !important;
            border-radius: 8px 8px 0 0 !important;
            white-space: nowrap !important;
            transition: background-color 0.15s ease, color 0.15s ease !important;
        }}
        button[data-baseweb="tab"]:hover {{
            background-color: #EEF2FF !important;
            color: var(--pbl-accent) !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] {{
            font-weight: 600 !important;
            color: var(--pbl-accent) !important;
            background-color: rgba(79, 70, 229, 0.06) !important;
        }}

        /* Main Area Buttons */
        section[data-testid="stMain"] div.stButton > button,
        section[data-testid="stMain"] div[data-testid="stFormSubmitButton"] > button {{
            border-radius: 8px !important;
            font-weight: 550 !important;
            font-size: 0.85rem !important;
            padding: 0.45rem 0.95rem !important;
            border: 1px solid var(--pbl-border) !important;
            background-color: var(--pbl-card) !important;
            color: var(--pbl-text) !important;
            transition: all 0.15s ease !important;
        }}
        section[data-testid="stMain"] div.stButton > button:hover,
        section[data-testid="stMain"] div[data-testid="stFormSubmitButton"] > button:hover {{
            border-color: var(--pbl-accent) !important;
            color: var(--pbl-accent) !important;
            background-color: var(--pbl-accent-soft) !important;
        }}
        section[data-testid="stMain"] div[data-testid="stFormSubmitButton"] > button {{
            background-color: var(--pbl-accent) !important;
            color: #FFFFFF !important;
            border-color: var(--pbl-accent) !important;
        }}
        section[data-testid="stMain"] div[data-testid="stFormSubmitButton"] > button:hover {{
            background-color: #4338CA !important;
            color: #FFFFFF !important;
            border-color: #4338CA !important;
        }}
        section[data-testid="stMain"] div[data-testid="stFormSubmitButton"] > button p {{
            color: #FFFFFF !important;
        }}

        /* Inputs & Tables */
        div[data-baseweb="input"], div[data-baseweb="select"], div[data-baseweb="textarea"] {{
            border-radius: 8px !important;
        }}
        div[data-testid="stDataFrame"] {{
            border: 1px solid var(--pbl-border);
            border-radius: 10px;
            overflow: hidden;
            background: var(--pbl-card);
        }}
        details[data-testid="stExpander"] {{
            border-radius: 10px !important;
            border: 1px solid var(--pbl-border) !important;
            background: var(--pbl-card) !important;
        }}

        /* Responsive Breakpoints (Tablet & Mobile) */
        @media (max-width: 1024px) {{
            .block-container {{
                padding-left: 1.25rem !important;
                padding-right: 1.25rem !important;
            }}
        }}
        @media (max-width: 768px) {{
            .block-container {{
                padding-top: 1rem !important;
                padding-left: 0.85rem !important;
                padding-right: 0.85rem !important;
            }}
            .pbl-page-header {{
                flex-direction: column;
                align-items: flex-start;
                gap: 0.5rem;
            }}
            .pbl-page-title {{
                font-size: 1.35rem !important;
            }}
            .pbl-kpi-value {{
                font-size: 1.3rem !important;
            }}
            button[data-baseweb="tab"] {{
                padding: 0.45rem 0.7rem !important;
                font-size: 0.8rem !important;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
