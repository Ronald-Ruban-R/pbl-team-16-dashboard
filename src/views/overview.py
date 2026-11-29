"""
Cohort & Team Overview View (`src/views/overview.py`).

Enterprise monitoring hub organized into four structured tabs:
1. `Team Monitoring`: Responsive grid of structured team cards with health pills and drill-down actions.
2. `Comparison Matrix`: Sortable cross-team comparison table with visual progress columns.
3. `Progress Analytics`: Clean Indigo/Slate Plotly charts for Reported vs. Verified progress and Task Distribution.
4. `Alerts & Validation`: Severity-coded alert center and collapsible JSON validation diagnostics.
"""

from __future__ import annotations

from typing import Dict, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.analytics import TeamEvaluationSummary
from src.config import DashboardConfig
from src.github_client import GitHubCohortClient
from src.ui_components import (
    render_alert_banner,
    render_empty_state,
    render_kpi_row,
    render_section_header,
    render_team_card,
)
from src.ui_theme import (
    COLORS,
    format_health_badge,
    render_page_header,
    style_plotly_figure,
)


def _navigate_to_team_workspace(repo_name: str) -> None:
    st.session_state["selected_repo"] = repo_name
    nav_opts = st.session_state.get("_nav_options", [])
    for target_page in ("Team Workspace & Profile", "Individual Team Workspace"):
        if target_page in nav_opts:
            st.session_state["active_page"] = target_page
            st.rerun()


def render_overview_page(
    evaluations: Dict[str, TeamEvaluationSummary],
    config: DashboardConfig,
    github_client: Optional[GitHubCohortClient] = None,
) -> None:
    """Render the Enterprise Cohort / Team Overview page."""
    is_single = len(evaluations) == 1
    latest_sync = next(
        (ev.snapshot.fetched_at_utc for ev in evaluations.values() if ev.snapshot.fetched_at_utc),
        "Live",
    )

    h_col1, h_col2 = st.columns([4, 1])
    with h_col1:
        render_page_header(
            eyebrow=f"PBL Cohort-X · {config.github_org}",
            title="Team Overview & Health Summary" if is_single else "Cohort Overview & Team Monitoring",
            subtitle=(
                f"Real-time repository health, verified vs. reported progress, and governance diagnostics · "
                f"Last synced: {latest_sync}"
            ),
        )
    with h_col2:
        st.write("")
        if github_client and st.button("Refresh Data", key="overview_refresh_btn", use_container_width=True):
            github_client.clear_cache()
            st.rerun()

    if not evaluations:
        render_empty_state(
            title="No Authorized Repositories",
            description="No team repositories are currently authorized for your account in Streamlit Secrets.",
            icon="git-branch",
        )
        return

    accessible_evals = [ev for ev in evaluations.values() if ev.snapshot.accessible]
    on_track_count = sum(1 for ev in accessible_evals if ev.health_status == "On Track")
    avg_verified = (
        round(sum(ev.verified_progress_pct for ev in accessible_evals) / len(accessible_evals), 1)
        if accessible_evals
        else 0.0
    )
    total_open_tasks = sum(max(0, ev.total_tasks - ev.completed_tasks) for ev in accessible_evals)
    total_alerts = sum(len(ev.alerts) for ev in evaluations.values())
    high_alerts = sum(1 for ev in evaluations.values() for a in ev.alerts if a.severity == "high")

    render_kpi_row(
        [
            {
                "label": "Connected Repositories",
                "value": f"{len(accessible_evals)} / {len(evaluations)}",
                "context": "Active private GitHub repos",
                "icon": "git-branch",
                "tone": "success" if len(accessible_evals) == len(evaluations) else "warning",
            },
            {
                "label": "Teams On Track",
                "value": f"{on_track_count} / {len(evaluations)}",
                "context": "Meeting schedule & evidence checks",
                "icon": "shield-check",
                "tone": "success" if on_track_count == len(evaluations) else "primary",
            },
            {
                "label": "Avg Verified Progress",
                "value": f"{avg_verified:.1f}%",
                "context": "Repo-verified milestones & tasks",
                "icon": "trending-up",
                "tone": "primary",
            },
            {
                "label": "Active Alerts & Open Tasks",
                "value": f"{total_alerts} · {total_open_tasks}",
                "context": f"{high_alerts} critical alerts · {total_open_tasks} open tasks",
                "icon": "alert-triangle",
                "tone": "error" if high_alerts > 0 else ("warning" if total_alerts > 0 else "success"),
            },
        ]
    )

    tab_cards, tab_matrix, tab_charts, tab_alerts = st.tabs(
        [
            "Team Monitoring",
            "Comparison Matrix",
            "Progress Analytics",
            f"Alerts & Validation ({total_alerts})",
        ]
    )

    # ------------------------------------------------------------------
    # Tab 1: Team Monitoring Cards
    # ------------------------------------------------------------------
    with tab_cards:
        cols_per_row = 1 if is_single else 2
        repo_names = list(evaluations.keys())
        for i in range(0, len(repo_names), cols_per_row):
            row_cols = st.columns(cols_per_row)
            for col_idx, repo_name in enumerate(repo_names[i : i + cols_per_row]):
                with row_cols[col_idx]:
                    render_team_card(
                        repo_name=repo_name,
                        ev=evaluations[repo_name],
                        on_open_callback=_navigate_to_team_workspace,
                    )

    # ------------------------------------------------------------------
    # Tab 2: Comparison Matrix
    # ------------------------------------------------------------------
    with tab_matrix:
        render_section_header("Cross-Team Performance Matrix", icon="layout-grid", meta=f"{len(evaluations)} repositories")
        rows = []
        for repo_name, ev in evaluations.items():
            rows.append(
                {
                    "Repository": repo_name,
                    "Team Name": ev.display_team_name,
                    "Domain": ev.metadata.domain if ev.metadata else "General Engineering & Innovation",
                    "Health": format_health_badge(ev.health_status),
                    "Verified (%)": ev.verified_progress_pct,
                    "Reported (%)": ev.reported_progress_pct,
                    "Discrepancy (%)": ev.progress_discrepancy_pct,
                    "Tasks (Done/Total)": f"{ev.completed_tasks}/{ev.total_tasks}",
                    "Overdue": len(ev.overdue_tasks),
                    "Blocked": ev.blocked_tasks,
                    "Open Action Items": len(ev.unresolved_action_items),
                    "Last Commit (Days)": (
                        ev.days_since_last_commit if ev.days_since_last_commit is not None else "-"
                    ),
                }
            )
        st.dataframe(
            pd.DataFrame(rows),
            use_container_width=True,
            hide_index=True,
            column_config={
                "Verified (%)": st.column_config.ProgressColumn(
                    "Verified (%)", min_value=0, max_value=100, format="%.1f%%"
                ),
                "Reported (%)": st.column_config.ProgressColumn(
                    "Reported (%)", min_value=0, max_value=100, format="%.1f%%"
                ),
            },
        )

    # ------------------------------------------------------------------
    # Tab 3: Progress Analytics
    # ------------------------------------------------------------------
    with tab_charts:
        if not accessible_evals:
            render_empty_state(
                title="No Chart Data Available",
                description="Connect at least one accessible repository to render cohort progress analytics.",
                icon="trending-up",
            )
        else:
            c1, c2 = st.columns(2)
            with c1:
                with st.container(border=True):
                    render_section_header("Reported vs. Verified Progress", icon="trending-up", meta="Percentage (%)")
                    chart_df = pd.DataFrame(
                        [
                            {
                                "Team": ev.display_team_name,
                                "Reported Progress (%)": ev.reported_progress_pct,
                                "Verified Progress (%)": ev.verified_progress_pct,
                            }
                            for ev in accessible_evals
                        ]
                    )
                    fig = go.Figure()
                    fig.add_trace(
                        go.Bar(
                            x=chart_df["Team"],
                            y=chart_df["Reported Progress (%)"],
                            name="Reported (%)",
                            marker_color="#94A3B8",
                        )
                    )
                    fig.add_trace(
                        go.Bar(
                            x=chart_df["Team"],
                            y=chart_df["Verified Progress (%)"],
                            name="Verified (%)",
                            marker_color=COLORS["accent_primary"],
                        )
                    )
                    fig.update_layout(
                        barmode="group",
                        yaxis=dict(range=[0, 105], title="Completion (%)"),
                    )
                    st.plotly_chart(style_plotly_figure(fig, height=330), use_container_width=True)

            with c2:
                with st.container(border=True):
                    render_section_header("Task Status Distribution", icon="check-square", meta="Task count")
                    task_rows = []
                    for ev in accessible_evals:
                        not_started = max(
                            0,
                            ev.total_tasks
                            - ev.completed_tasks
                            - ev.in_progress_tasks
                            - ev.blocked_tasks
                            - ev.delayed_tasks,
                        )
                        for status_label, count_val in [
                            ("Completed", ev.completed_tasks),
                            ("In Progress", ev.in_progress_tasks),
                            ("Blocked", ev.blocked_tasks),
                            ("Delayed", ev.delayed_tasks),
                            ("Not Started", not_started),
                        ]:
                            task_rows.append(
                                {
                                    "Team": ev.display_team_name,
                                    "Status": status_label,
                                    "Tasks": count_val,
                                }
                            )
                    t_df = pd.DataFrame(task_rows)
                    fig2 = px.bar(
                        t_df,
                        x="Team",
                        y="Tasks",
                        color="Status",
                        barmode="stack",
                        color_discrete_map={
                            "Completed": COLORS["success"],
                            "In Progress": COLORS["accent_primary"],
                            "Blocked": COLORS["error"],
                            "Delayed": COLORS["warning"],
                            "Not Started": "#CBD5E1",
                        },
                    )
                    st.plotly_chart(style_plotly_figure(fig2, height=330), use_container_width=True)

    # ------------------------------------------------------------------
    # Tab 4: Alerts & Validation Center
    # ------------------------------------------------------------------
    with tab_alerts:
        render_section_header("Automated Governance & Risk Alerts", icon="alert-triangle", meta=f"{total_alerts} active")
        all_alerts = []
        severity_order = {"high": 0, "medium": 1, "low": 2}
        for repo_name, ev in evaluations.items():
            for a in ev.alerts:
                all_alerts.append((severity_order.get(a.severity, 3), repo_name, ev.display_team_name, a))
        all_alerts.sort(key=lambda x: x[0])

        if all_alerts:
            for _, repo_name, team_name, alert_item in all_alerts:
                render_alert_banner(
                    severity=alert_item.severity,
                    category=alert_item.category,
                    message=alert_item.message,
                    team_label=f"{team_name} ({repo_name})",
                )
        else:
            render_empty_state(
                title="All Repositories Healthy",
                description="No stale repositories, overdue tasks, blocked items, or progress discrepancies detected.",
                icon="shield-check",
            )

        val_rows = []
        for repo_name, ev in evaluations.items():
            for v in ev.validation_issues:
                val_rows.append(
                    {
                        "Repository": repo_name,
                        "File": v.file_path,
                        "Level": v.severity.upper(),
                        "Diagnostic": v.message,
                    }
                )
        if val_rows:
            with st.expander(f"JSON Schema & Template Diagnostics ({len(val_rows)})", expanded=False):
                st.dataframe(pd.DataFrame(val_rows), use_container_width=True, hide_index=True)
