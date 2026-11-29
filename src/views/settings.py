"""
Settings, GitHub Connection Diagnostics, Rate-Limit Monitor & Security Audit View (`src/views/settings.py`).

Administrative interface organized into three clean tabs:
1. `GitHub Connection & Cache`: Per-repo connectivity diagnostics and manual cache refresh.
2. `Security & Password Hasher`: Active session summary and PBKDF2-HMAC-SHA256 hash generator.
3. `SQLite Audit Log & Reset`: Security audit trail and confirmation-gated local SQLite reset controls.
"""

from __future__ import annotations

import sqlite3
from typing import Dict

import pandas as pd
import streamlit as st

from src.analytics import TeamEvaluationSummary
from src.config import DashboardConfig
from src.github_client import GitHubCohortClient
from src.security import AuthenticatedUser, hash_password_pbkdf2
from src.storage import MentorLocalStore
from src.ui_components import (
    render_alert_banner,
    render_empty_state,
    render_kpi_row,
    render_section_header,
)
from src.ui_theme import format_bool_indicator, render_page_header, render_role_pill


def render_settings_page(
    evaluations: Dict[str, TeamEvaluationSummary],
    config: DashboardConfig,
    github_client: GitHubCohortClient,
    user: AuthenticatedUser,
    local_store: MentorLocalStore,
) -> None:
    """Render the administrative Settings, Diagnostics & Security view."""
    render_page_header(
        eyebrow="System Administration",
        title="Settings, GitHub Diagnostics & Security",
        subtitle="Monitor GitHub API quota, verify repository connectivity, generate PBKDF2 password hashes, and inspect audit logs.",
        right_badge_html=render_role_pill(user.role.value),
    )

    rl = github_client.rate_limit
    quota_pct = int((rl.remaining / rl.limit) * 100) if rl.limit else 100
    render_kpi_row(
        [
            {
                "label": "Signed-In Account",
                "value": user.username,
                "context": f"Role: {user.role.value}",
                "icon": "users",
                "tone": "primary",
            },
            {
                "label": "GitHub Auth Mode",
                "value": github_client.auth.auth_mode,
                "context": f"Org: {config.github_org}",
                "icon": "shield-check",
                "tone": "success" if github_client.auth.is_configured else "error",
            },
            {
                "label": "API Quota Remaining",
                "value": f"{rl.remaining:,} / {rl.limit:,}",
                "context": f"{quota_pct}% hourly capacity available",
                "icon": "activity",
                "tone": "success" if quota_pct > 25 else ("warning" if quota_pct > 10 else "error"),
            },
            {
                "label": "Quota Reset (UTC)",
                "value": rl.reset_datetime_utc.strftime("%H:%M:%S") if rl.reset_datetime_utc else "N/A",
                "context": "GitHub core REST API window",
                "icon": "clock",
                "tone": "neutral",
            },
        ]
    )

    tab_gh, tab_sec, tab_db = st.tabs(
        [
            "GitHub Connection & Cache",
            "Security & Password Hasher",
            "SQLite Audit Log & Reset",
        ]
    )

    # ------------------------------------------------------------------
    # Tab 1: GitHub Connection Diagnostics & Cache Refresh
    # ------------------------------------------------------------------
    with tab_gh:
        render_section_header("Repository Connectivity Diagnostics", icon="git-branch", meta=f"{len(evaluations)} configured")
        diag_rows = []
        for repo_name, ev in evaluations.items():
            snap = ev.snapshot
            diag_rows.append(
                {
                    "Organization": snap.org,
                    "Repository": repo_name,
                    "Team Name": ev.display_team_name,
                    "Status": format_bool_indicator(snap.accessible, "Connected", "Unreachable"),
                    "HTTP": snap.status_code,
                    "Visibility": "Private" if snap.private else "Public",
                    "Default Branch": snap.default_branch if snap.accessible else "-",
                    "Files Indexed": sum(1 for e in snap.tree_entries if e.item_type == "file"),
                    "Recent Commits": len(snap.recent_commits),
                    "Fetched At (UTC)": snap.fetched_at_utc,
                    "Diagnostic Message": snap.error_message or "OK",
                }
            )
        st.dataframe(pd.DataFrame(diag_rows), use_container_width=True, hide_index=True)

        render_section_header("Cache Controls", icon="activity", meta=f"TTL: {config.cache_ttl_seconds}s")
        with st.container(border=True):
            c_btn1, c_btn2 = st.columns(2)
            with c_btn1:
                st.caption("Clear all cached snapshots and pull fresh trees and JSON files from GitHub.")
                if st.button("Clear API Cache & Refresh All Repositories", use_container_width=True):
                    github_client.clear_cache()
                    local_store.log_audit_event(
                        username=user.username,
                        role=user.role.value,
                        action="manual_cache_refresh_all",
                        details="Cleared all cached GitHub repository snapshots.",
                    )
                    st.success("Cache cleared. Reloading fresh repository data from GitHub...")
                    st.rerun()

            with c_btn2:
                st.caption("Refresh a single repository snapshot without clearing other cached teams.")
                single_refresh = st.selectbox(
                    "Refresh a Single Repository",
                    options=[""] + list(evaluations.keys()),
                    format_func=lambda x: "Select a repository to refresh..." if x == "" else x,
                    label_visibility="collapsed",
                )
                if single_refresh and st.button(f"Refresh `{single_refresh}`", use_container_width=True):
                    github_client.clear_cache(single_refresh)
                    st.rerun()

    # ------------------------------------------------------------------
    # Tab 2: Security Session & Password Hash Generator
    # ------------------------------------------------------------------
    with tab_sec:
        render_section_header("Active User Session", icon="shield-check")
        with st.container(border=True):
            st.write(
                f"- **Username:** `{user.username}`\n"
                f"- **Display Name:** {user.display_name}\n"
                f"- **Role:** `{user.role.value}`\n"
                f"- **Authorized Repositories:** {', '.join(f'`{r}`' for r in config.team_repos if user.can_access_repo(r))}"
            )

        if user.can_manage_settings():
            render_section_header("PBKDF2-HMAC-SHA256 Password Hash Generator", icon="settings", meta="260,000 iterations")
            with st.container(border=True):
                st.caption(
                    "Generate a salted PBKDF2-HMAC-SHA256 hash for any mentor, team lead, or student account "
                    "to paste into `.streamlit/secrets.toml` (or Streamlit Cloud Secrets). Plaintext passwords are never stored."
                )
                pw_col1, pw_col2 = st.columns([2.2, 1])
                pw_input = pw_col1.text_input("Enter password to hash", type="password", key="pw_gen_input")
                with pw_col2:
                    st.write("")
                    gen_clicked = st.button("Generate Hash", key="btn_pw_gen", use_container_width=True)
                if pw_input and gen_clicked:
                    generated = hash_password_pbkdf2(pw_input)
                    st.code(f'password_hash = "{generated}"', language="toml")

    # ------------------------------------------------------------------
    # Tab 3: Local SQLite Audit Log & Confirmation-Gated Reset
    # ------------------------------------------------------------------
    with tab_db:
        if not local_store.available:
            render_alert_banner("medium", "Local SQLite Unavailable", local_store.last_error or "Database connection unavailable.")
        else:
            render_section_header("Recent Security & Action Audit Log", icon="database", meta="Latest 50 events")
            logs = local_store.get_recent_audit_logs(limit=50)
            if logs:
                st.dataframe(pd.DataFrame(logs), use_container_width=True, hide_index=True)
            else:
                render_empty_state(
                    title="No Audit Events Yet",
                    description="Authentication events, JSON commits, and manual cache refreshes will appear here.",
                    icon="database",
                )

            if user.can_manage_settings():
                render_section_header("Local Database Maintenance", icon="alert-triangle", meta="Danger Zone")
                with st.expander("Reset / Clear Local SQLite Database Tables", expanded=False):
                    render_alert_banner(
                        "medium",
                        "Local-Only Destructive Action",
                        "Clearing local SQLite tables permanently removes local drafts or audit logs stored on this server. It never deletes any files in your GitHub repositories.",
                    )
                    confirm_reset = st.checkbox(
                        "I understand this permanently clears the selected local SQLite table.",
                        value=False,
                        key="confirm_sqlite_reset",
                    )
                    r_col1, r_col2, r_col3 = st.columns(3)
                    if r_col1.button("Clear Audit Log", disabled=not confirm_reset, use_container_width=True):
                        with sqlite3.connect(local_store.db_path) as conn:
                            conn.execute("DELETE FROM audit_log")
                            conn.commit()
                        st.success("Cleared `audit_log` table.")
                        st.rerun()
                    if r_col2.button("Clear Saved Review Drafts", disabled=not confirm_reset, use_container_width=True):
                        with sqlite3.connect(local_store.db_path) as conn:
                            conn.execute("DELETE FROM mentor_feedback_drafts")
                            conn.commit()
                        st.success("Cleared `mentor_feedback_drafts` table.")
                        st.rerun()
                    if r_col3.button("Clear Custom Settings", disabled=not confirm_reset, use_container_width=True):
                        with sqlite3.connect(local_store.db_path) as conn:
                            conn.execute("DELETE FROM mentor_settings")
                            conn.commit()
                        st.success("Cleared `mentor_settings` table.")
                        st.rerun()
