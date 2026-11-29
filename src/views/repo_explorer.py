"""
Repository Explorer & Safe File Preview View (`src/views/repo_explorer.py`).

Developer-oriented repository file browser preserving:
- Interactive folder navigation, filename search, and extension filtering.
- Safe inline preview for Markdown, JSON, source code, CSV/TSV tables, images, and PDFs.
- File metadata readout and direct links to GitHub.
"""

from __future__ import annotations

import html
import io
from pathlib import Path
from typing import Dict, List

import pandas as pd
import streamlit as st

from src.analytics import TeamEvaluationSummary
from src.config import (
    PREVIEWABLE_IMAGE_EXTENSIONS,
    PREVIEWABLE_PDF_EXTENSIONS,
    PREVIEWABLE_TEXT_EXTENSIONS,
)
from src.github_client import GitHubCohortClient, RepoFileEntry
from src.security import AccessControlManager, AuthenticatedUser, sanitize_markdown_for_display
from src.ui_components import (
    render_alert_banner,
    render_empty_state,
    render_section_header,
)
from src.ui_theme import render_page_header


def render_repo_explorer_page(
    evaluations: Dict[str, TeamEvaluationSummary],
    github_client: GitHubCohortClient,
    user: AuthenticatedUser,
    access_manager: AccessControlManager,
) -> None:
    """Render the developer-oriented Repository Explorer and File Viewer."""
    render_page_header(
        eyebrow="Source & Artifact Browser",
        title="Repository Explorer",
        subtitle="Browse repository folders, search files by path or extension, and preview code, Markdown, CSVs, images, and PDFs inline.",
    )

    authorized_repos = [r for r in evaluations.keys() if user.can_access_repo(r)]
    if not authorized_repos:
        st.error("No authorized team repositories available.")
        return

    with st.container(border=True):
        top_c1, top_c2, top_c3 = st.columns([1.3, 1.5, 1])
        with top_c1:
            selected_repo = (
                authorized_repos[0]
                if len(authorized_repos) == 1
                else st.selectbox(
                    "Repository",
                    options=authorized_repos,
                    format_func=lambda r: f"{r} — {evaluations[r].display_team_name}",
                    key="explorer_repo_select",
                )
            )
        access_manager.authorize_repo_access(user, selected_repo)
        ev = evaluations[selected_repo]

        all_files: List[RepoFileEntry] = (
            [e for e in ev.snapshot.tree_entries if e.item_type == "file"]
            if ev.snapshot.accessible
            else []
        )
        available_exts = sorted({Path(f.path).suffix.lower() for f in all_files if Path(f.path).suffix})

        with top_c2:
            search_query = st.text_input(
                "Search by filename or path",
                value="",
                placeholder="e.g., Litrature-survey/, metadata.json, main.py",
                key=f"explorer_search_{selected_repo}",
            ).strip().lower()
        with top_c3:
            ext_filter = st.selectbox(
                "Extension",
                options=["All Types"] + available_exts,
                key=f"explorer_ext_{selected_repo}",
            )

    if not ev.snapshot.accessible:
        render_alert_banner("high", "Repository Unavailable", ev.snapshot.error_message or "Repository inaccessible.")
        return

    all_dirs: List[str] = sorted(
        {""} | {e.path for e in ev.snapshot.tree_entries if e.item_type == "dir"}
    )

    nav_col, preview_col = st.columns([1.1, 1.9])

    with nav_col:
        with st.container(border=True):
            render_section_header("Directory Tree", icon="folder-code", meta=f"{len(all_files)} files")
            selected_dir = st.selectbox(
                "Folder",
                options=all_dirs,
                format_func=lambda d: "/ (Repository Root)" if d == "" else f"/{d}",
                key=f"explorer_dir_{selected_repo}",
            )

            if search_query or ext_filter != "All Types":
                matching_files = [
                    f
                    for f in all_files
                    if (not search_query or search_query in f.path.lower())
                    and (ext_filter == "All Types" or Path(f.path).suffix.lower() == ext_filter)
                ]
            else:
                if selected_dir == "":
                    matching_files = [f for f in all_files if "/" not in f.path]
                else:
                    prefix = selected_dir.rstrip("/") + "/"
                    matching_files = [
                        f
                        for f in all_files
                        if f.path.startswith(prefix) and "/" not in f.path[len(prefix) :]
                    ]
                if not matching_files:
                    matching_files = [
                        f
                        for f in all_files
                        if selected_dir == "" or f.path.startswith(selected_dir.rstrip("/") + "/")
                    ]

            if not matching_files:
                render_empty_state(
                    title="No Matching Files",
                    description="Try selecting another folder or clearing your filename/extension filters.",
                    icon="folder-code",
                )
                selected_file_path = None
            else:
                file_paths = [f.path for f in matching_files]
                selected_file_path = st.selectbox(
                    f"Select File ({len(file_paths)})",
                    options=file_paths,
                    key=f"explorer_file_{selected_repo}",
                )
                dir_rows = [
                    {
                        "File": f.name,
                        "Size (KB)": round(f.size / 1024.0, 1),
                    }
                    for f in matching_files[:50]
                ]
                st.dataframe(pd.DataFrame(dir_rows), use_container_width=True, hide_index=True)

    with preview_col:
        with st.container(border=True):
            render_section_header("File Preview & Metadata", icon="file-text")
            if not selected_file_path:
                render_empty_state(
                    title="Select a File to Inspect",
                    description="Choose any file from the directory panel on the left to view its contents inline.",
                    icon="file-text",
                )
                return

            file_res = github_client.fetch_file_content(
                repo_name=selected_repo,
                file_path=selected_file_path,
                ref=ev.snapshot.default_branch,
            )

            ext = Path(selected_file_path).suffix.lower()
            meta_bar_right = (
                f"<a href='{html.escape(file_res.html_url)}' target='_blank' "
                f"style='color:#4F46E5;font-weight:600;text-decoration:none;font-size:0.82rem;'>Open on GitHub ↗</a>"
                if file_res.html_url
                else ""
            )
            st.markdown(
                f"<div style='display:flex;align-items:center;justify-content:space-between;gap:0.75rem;"
                f"padding:0.55rem 0.75rem;background:#F7F8FA;border:1px solid #E5E7EB;border-radius:8px;margin-bottom:0.75rem;'>"
                f"  <div style='font-size:0.82rem;color:#172033;font-family:monospace;word-break:break-all;'>"
                f"    <strong>{html.escape(selected_file_path)}</strong> "
                f"    <span style='color:#64748B;font-family:Inter,sans-serif;'>· {file_res.size:,} bytes · {ext or 'file'}</span>"
                f"  </div>"
                f"  <div style='flex-shrink:0;'>{meta_bar_right}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )

            if not file_res.exists:
                render_alert_banner("medium", "File Not Loaded", file_res.error_message or "File could not be retrieved.")
                return

            if file_res.too_large_for_preview:
                render_alert_banner("info", "File Exceeds Inline Preview Limit", file_res.error_message or "Open directly on GitHub.")
                return

            if ext in PREVIEWABLE_IMAGE_EXTENSIONS and file_res.raw_bytes:
                st.image(file_res.raw_bytes, caption=selected_file_path, use_container_width=True)
            elif ext in PREVIEWABLE_PDF_EXTENSIONS and file_res.raw_bytes:
                st.download_button(
                    label=f"Download {Path(selected_file_path).name}",
                    data=file_res.raw_bytes,
                    file_name=Path(selected_file_path).name,
                    mime="application/pdf",
                )
                st.caption("PDF file ready for download or direct viewing via the GitHub link above.")
            elif ext in (".csv", ".tsv") and file_res.text_content is not None:
                sep = "\t" if ext == ".tsv" else ","
                try:
                    df_csv = pd.read_csv(io.StringIO(file_res.text_content), sep=sep)
                    st.dataframe(df_csv.head(200), use_container_width=True, hide_index=True)
                except Exception:
                    st.code(file_res.text_content[:15000], language="text")
            elif ext in (".md", ".markdown") and file_res.text_content is not None:
                view_mode = st.radio(
                    "Markdown View",
                    options=["Rendered Markdown", "Raw Source"],
                    horizontal=True,
                    label_visibility="collapsed",
                    key=f"md_mode_{selected_repo}_{selected_file_path}",
                )
                if view_mode == "Rendered Markdown":
                    st.markdown(sanitize_markdown_for_display(file_res.text_content))
                else:
                    st.code(file_res.text_content, language="markdown")
            elif ext in PREVIEWABLE_TEXT_EXTENSIONS and file_res.text_content is not None:
                lang_map = {
                    ".json": "json",
                    ".py": "python",
                    ".js": "javascript",
                    ".ts": "typescript",
                    ".html": "html",
                    ".css": "css",
                    ".sql": "sql",
                    ".sh": "bash",
                    ".yaml": "yaml",
                    ".yml": "yaml",
                    ".toml": "toml",
                }
                st.code(file_res.text_content, language=lang_map.get(ext, "text"))
            elif file_res.text_content is not None:
                st.code(file_res.text_content[:15000], language="text")
            else:
                render_empty_state(
                    title="Binary Artifact",
                    description="Inline preview is not supported for this binary format. Use 'Open on GitHub' above to download.",
                    icon="file-text",
                )
