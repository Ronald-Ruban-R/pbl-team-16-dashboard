"""
Research, Documentation, Datasets & Competitions Tracker (`src/views/research_competitions.py`).

Indexes and compares artifacts across:
- Research & Literature (`Litrature-survey/`, `induvidual-research/`, `research/`, `papers/`)
- Technical Documentation (`documentation/`, `docs/`, `src/`)
- Datasets & Experiments (`datasets/`, `data/`, `experiments/`)
- Competitions & Achievements (`competitions/`, `certificates/`, `awards/`)
"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd
import streamlit as st

from src.analytics import TeamEvaluationSummary
from src.security import AccessControlManager, AuthenticatedUser
from src.ui_components import (
    render_empty_state,
    render_kpi_row,
    render_section_header,
)
from src.ui_theme import render_page_header


TRACKED_ARTIFACT_CATEGORIES = (
    "Research & Literature",
    "Technical Documentation",
    "Datasets & Experiments",
    "Competitions & Achievements",
    "Deliverables & Releases",
    "Meeting Notes & Reports",
)


def render_research_competitions_page(
    evaluations: Dict[str, TeamEvaluationSummary],
    user: AuthenticatedUser,
    access_manager: AccessControlManager,
) -> None:
    """Render the Research, Documentation & Competitions artifact tracker."""
    render_page_header(
        eyebrow="Engineering Evidence & Resources",
        title="Research, Technical Docs & Competitions",
        subtitle=(
            "Track literature surveys, individual research, architecture specifications, experimental datasets, "
            "certificates, and competition entries across repositories."
        ),
    )

    authorized_repos = [r for r in evaluations.keys() if user.can_access_repo(r)]
    if not authorized_repos:
        st.error("No authorized team repositories available.")
        return

    total_research = 0
    total_docs = 0
    total_datasets = 0
    total_comp = 0
    for r in authorized_repos:
        cat_map = evaluations[r].categorized_files
        total_research += len(cat_map.get("Research & Literature", []))
        total_docs += len(cat_map.get("Technical Documentation", []))
        total_datasets += len(cat_map.get("Datasets & Experiments", []))
        total_comp += len(cat_map.get("Competitions & Achievements", []))

    render_kpi_row(
        [
            {
                "label": "Research & Literature",
                "value": str(total_research),
                "context": "Surveys & individual studies",
                "icon": "book-open",
                "tone": "primary",
            },
            {
                "label": "Technical Docs & Source",
                "value": str(total_docs),
                "context": "Architecture specs & src/",
                "icon": "folder-code",
                "tone": "info",
            },
            {
                "label": "Datasets & Experiments",
                "value": str(total_datasets),
                "context": "Logs, CSVs & benchmarks",
                "icon": "database",
                "tone": "success",
            },
            {
                "label": "Competitions & Awards",
                "value": str(total_comp),
                "context": "Hackathons & certificates",
                "icon": "award",
                "tone": "warning" if total_comp == 0 else "success",
            },
        ]
    )

    tab_artifacts, tab_summary = st.tabs(
        [
            "Artifact Directory",
            "Category Breakdown by Team",
        ]
    )

    with tab_artifacts:
        with st.container(border=True):
            f_col1, f_col2, f_col3 = st.columns([1.2, 1.4, 1.4])
            with f_col1:
                selected_team = (
                    authorized_repos[0]
                    if len(authorized_repos) == 1
                    else st.selectbox(
                        "Filter by Team",
                        options=["All Authorized Teams"] + authorized_repos,
                        format_func=lambda r: (
                            r if r == "All Authorized Teams" else f"{r} — {evaluations[r].display_team_name}"
                        ),
                    )
                )
            with f_col2:
                selected_category = st.selectbox(
                    "Filter by Category",
                    options=["All Categories"] + list(TRACKED_ARTIFACT_CATEGORIES),
                )
            with f_col3:
                keyword = st.text_input(
                    "Search Filename", value="", placeholder="e.g., survey, architecture, dataset"
                ).strip().lower()

        target_repos = authorized_repos if selected_team == "All Authorized Teams" else [selected_team]
        for r in target_repos:
            access_manager.authorize_repo_access(user, r)

        artifact_rows: List[Dict[str, str]] = []
        for r in target_repos:
            ev = evaluations[r]
            if not ev.snapshot.accessible:
                continue
            for cat_name, entries in ev.categorized_files.items():
                if selected_category != "All Categories" and cat_name != selected_category:
                    continue
                for entry in entries:
                    if keyword and keyword not in entry.path.lower():
                        continue
                    artifact_rows.append(
                        {
                            "Repository": r,
                            "Team": ev.display_team_name,
                            "Category": cat_name,
                            "File Name": entry.name,
                            "Repository Path": entry.path,
                            "Size (KB)": f"{entry.size / 1024.0:.1f}",
                            "GitHub URL": entry.html_url,
                        }
                    )

        render_section_header("Indexed Artifacts", icon="book-open", meta=f"{len(artifact_rows)} files")
        if not artifact_rows:
            render_empty_state(
                title="No Matching Artifacts Found",
                description="Upload files into Litrature-survey/, induvidual-research/, datasets/, competitions/, certificates/, or presentations/ in your GitHub repository.",
                icon="book-open",
            )
        else:
            st.dataframe(
                pd.DataFrame(artifact_rows),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "GitHub URL": st.column_config.LinkColumn("GitHub Link", display_text="Open File ↗"),
                },
            )

    with tab_summary:
        render_section_header("Artifact Volume by Team & Category", icon="layout-grid")
        matrix_rows = []
        for r in authorized_repos:
            ev = evaluations[r]
            cat_map = ev.categorized_files
            matrix_rows.append(
                {
                    "Repository": r,
                    "Team Name": ev.display_team_name,
                    "Research & Literature": len(cat_map.get("Research & Literature", [])),
                    "Technical Documentation": len(cat_map.get("Technical Documentation", [])),
                    "Datasets & Experiments": len(cat_map.get("Datasets & Experiments", [])),
                    "Competitions & Achievements": len(cat_map.get("Competitions & Achievements", [])),
                    "Deliverables & Releases": len(cat_map.get("Deliverables & Releases", [])),
                    "Meeting Notes": len(cat_map.get("Meeting Notes & Reports", [])),
                }
            )
        st.dataframe(pd.DataFrame(matrix_rows), use_container_width=True, hide_index=True)
