"""
Universal PBL Cohort-X Dashboard Entry Point (`app.py`).

Dynamically adapts via `.streamlit/secrets.toml` to:
- Mode A: Individual Team Dashboard (`repositories = ["pbl-team-XX"]`)
- Mode B: Cohort-Wide Mentor Dashboard (`repositories = ["pbl-team-13", ... "pbl-team-18"]`)

Features an enterprise dark navy (`#17243A`) grouped sidebar navigation panel,
role-based access control (`owner`, `mentor`, `student`), and zero hardcoded team values.
"""

from __future__ import annotations

import html
import inspect
from pathlib import Path
from typing import Any, Dict, List, Tuple

import streamlit as st

from src.analytics import TeamEvaluationSummary, evaluate_team_repository
from src.config import DashboardConfig, format_repo_display_name, to_plain_dict
from src.github_client import GitHubAuthProvider, GitHubCohortClient
from src.security import AccessControlManager, AuthenticatedUser
from src.storage import MentorLocalStore
from src.ui_components import lucide_icon
from src.ui_theme import apply_clean_theme, render_role_pill
from src.views.overview import render_overview_page
from src.views.repo_explorer import render_repo_explorer_page
from src.views.research_competitions import render_research_competitions_page
from src.views.reviews import render_reviews_page
from src.views.settings import render_settings_page
from src.views.tasks_progress import render_tasks_progress_page
from src.views.team_workspace import render_team_workspace_page
from src.views.timeline import render_timeline_page


def _get_grouped_navigation(is_single_team: bool) -> List[Tuple[str, List[Tuple[str, str]]]]:
    """
    Return grouped enterprise navigation sections:
    `[(GroupLabel, [(internal_page_key, display_label), ...]), ...]`
    """
    if is_single_team:
        return [
            (
                "WORKSPACE",
                [
                    ("Team Workspace & Profile", "Team Workspace"),
                    ("Tasks, Progress & Live GitHub Sync", "Tasks & Progress"),
                    ("Overview & Alerts", "Overview & Alerts"),
                ],
            ),
            (
                "PROJECT MANAGEMENT",
                [
                    ("Timeline & Milestones", "Timeline & Milestones"),
                    ("Reviews & Mentor Feedback", "Reviews & Feedback"),
                ],
            ),
            (
                "RESOURCES",
                [
                    ("Repository Explorer", "Repository Explorer"),
                    ("Research & Competitions", "Research & Competitions"),
                ],
            ),
            (
                "SYSTEM",
                [
                    ("Settings & Diagnostics", "Settings & Diagnostics"),
                ],
            ),
        ]

    return [
        (
            "WORKSPACE",
            [
                ("Overview & Cohort Comparison", "Cohort Overview"),
                ("Individual Team Workspace", "Team Workspace"),
                ("Progress & Tasks", "Tasks & Progress"),
            ],
        ),
        (
            "PROJECT MANAGEMENT",
            [
                ("Timeline & Milestones", "Timeline & Milestones"),
                ("Reviews & Feedback", "Reviews & Feedback"),
            ],
        ),
        (
            "RESOURCES",
            [
                ("Repository Explorer", "Repository Explorer"),
                ("Research & Competitions", "Research & Competitions"),
            ],
        ),
        (
            "SYSTEM",
            [
                ("Settings & Diagnostics", "Settings & Diagnostics"),
            ],
        ),
    ]


def _parse_toml_file(path: Path) -> Dict[str, Any]:
    """Parse a local TOML file using `tomllib` (Python 3.11+) or `toml` fallback."""
    try:
        import tomllib
        with open(path, "rb") as f:
            return tomllib.load(f)
    except ImportError:
        try:
            import toml  # type: ignore
            return dict(toml.load(str(path)))
        except Exception:
            return {}
    except Exception:
        return {}


def _load_streamlit_secrets() -> Dict[str, Any]:
    """Load secrets reliably from `.streamlit/secrets.toml` or `st.secrets`."""
    app_dir = Path(__file__).resolve().parent
    candidate_paths: List[Path] = [
        app_dir / ".streamlit" / "secrets.toml",
        app_dir / ".streamlit" / "secrets.toml.txt",
        app_dir / ".streamlit" / "secrets.toml.toml",
        Path.cwd() / ".streamlit" / "secrets.toml",
    ]
    for p in candidate_paths:
        if p.is_file():
            loaded = _parse_toml_file(p)
            if loaded:
                return to_plain_dict(loaded)

    try:
        plain = to_plain_dict(st.secrets)
        if isinstance(plain, dict) and plain:
            return plain
    except Exception:
        pass

    return {}


def _get_or_init_services(secrets_map: Dict[str, Any]):
    needs_reinit = False
    if "access_manager" in st.session_state:
        cached_acm: AccessControlManager = st.session_state["access_manager"]
        if not cached_acm.is_auth_configured() and bool(secrets_map):
            needs_reinit = True

    if "dashboard_config" not in st.session_state or needs_reinit:
        st.session_state["dashboard_config"] = DashboardConfig.from_mapping(secrets_map)
    config: DashboardConfig = st.session_state["dashboard_config"]

    if "access_manager" not in st.session_state or needs_reinit:
        st.session_state["access_manager"] = AccessControlManager(
            secrets_map=secrets_map,
            configured_repos=config.team_repos,
        )
    access_manager: AccessControlManager = st.session_state["access_manager"]

    if "github_client" not in st.session_state or needs_reinit:
        auth_provider = GitHubAuthProvider.from_secrets(secrets_map=secrets_map, config=config)
        st.session_state["github_client"] = GitHubCohortClient(config=config, auth_provider=auth_provider)
    github_client: GitHubCohortClient = st.session_state["github_client"]

    if "local_store" not in st.session_state:
        st.session_state["local_store"] = MentorLocalStore(db_path=config.sqlite_db_path)
    local_store: MentorLocalStore = st.session_state["local_store"]

    return config, access_manager, github_client, local_store


def _render_login_screen(
    access_manager: AccessControlManager,
    local_store: MentorLocalStore,
    config: DashboardConfig,
    dashboard_title: str,
    is_single_team: bool,
) -> None:
    st.write("")
    st.write("")
    col_left, col_center, col_right = st.columns([1, 1.25, 1])
    with col_center:
        with st.container(border=True):
            mode_label = "Team Project Workspace" if is_single_team else "Cohort Mentor Portal"
            st.markdown(
                f"<div style='display:flex;align-items:center;gap:0.75rem;margin-bottom:0.5rem;'>"
                f"  <div class='pbl-brand-mark'>{lucide_icon('layers', size=18, color='#FFFFFF')}</div>"
                f"  <div>"
                f"    <div style='font-size:0.72rem;font-weight:600;color:#4F46E5;text-transform:uppercase;letter-spacing:0.06em;'>"
                f"      PBL Cohort-X · {mode_label}</div>"
                f"    <div style='font-size:1.2rem;font-weight:700;color:#172033;letter-spacing:-0.02em;'>"
                f"      {html.escape(dashboard_title)}</div>"
                f"  </div>"
                f"</div>",
                unsafe_allow_html=True,
            )
            st.caption(
                f"Organization: `{config.github_org}` · Scope: `{', '.join(config.team_repos)}`"
            )
            st.divider()

            if not access_manager.is_auth_configured():
                app_dir = Path(__file__).resolve().parent
                st.error(
                    "**Authentication Not Configured:** No valid user credentials found in "
                    f"`{app_dir / '.streamlit' / 'secrets.toml'}` (or Streamlit Cloud Secrets)."
                )
                if st.button("Reload Configuration", use_container_width=True):
                    st.session_state.clear()
                    st.rerun()
                return

            with st.form("universal_login_form", clear_on_submit=False, border=False):
                username = st.text_input("Username", placeholder="Enter your username")
                password = st.text_input("Password", type="password", placeholder="Enter your password")
                st.write("")
                submitted = st.form_submit_button("Sign In to Dashboard", use_container_width=True)

                if submitted:
                    user = access_manager.authenticate(username, password)
                    if user is not None:
                        st.session_state["authenticated_user"] = user
                        local_store.log_audit_event(
                            username=user.username,
                            role=user.role.value,
                            action="login_success",
                            details=f"Authenticated as {user.role.value}",
                        )
                        st.rerun()
                    else:
                        local_store.log_audit_event(
                            username=username or "unknown",
                            role="unauthenticated",
                            action="login_failure",
                            details="Invalid username or password attempt.",
                        )
                        st.error("Invalid username or password. Please verify your credentials.")


def _load_authorized_team_evaluations(
    user: AuthenticatedUser,
    config: DashboardConfig,
    github_client: GitHubCohortClient,
    local_store: MentorLocalStore,
) -> Dict[str, TeamEvaluationSummary]:
    evaluations: Dict[str, TeamEvaluationSummary] = {}
    authorized_repos = [r for r in config.team_repos if user.can_access_repo(r)]

    for repo_name in authorized_repos:
        snap = github_client.fetch_repository_snapshot(repo_name)
        custom_weights = local_store.get_setting(f"milestone_weights::{repo_name}", default=None)
        evaluations[repo_name] = evaluate_team_repository(
            snapshot=snap,
            config=config,
            custom_milestone_weights=custom_weights,
        )
    return evaluations


def _safe_invoke_view(func: Any, **kwargs: Any) -> None:
    """Invoke a view function matching only the keyword parameters accepted by its current signature."""
    try:
        sig = inspect.signature(func)
        accepted_kwargs = {}
        for param_name, param in sig.parameters.items():
            if param_name in kwargs:
                accepted_kwargs[param_name] = kwargs[param_name]
            elif param.kind == inspect.Parameter.VAR_KEYWORD:
                accepted_kwargs = kwargs
                break
        func(**accepted_kwargs)
    except Exception as exc:
        st.error(f"Error rendering view `{func.__name__}`: {exc}")


def main() -> None:
    secrets_map = _load_streamlit_secrets()
    config, access_manager, github_client, local_store = _get_or_init_services(secrets_map)

    is_single_team = len(config.team_repos) == 1
    dashboard_title = (
        f"{format_repo_display_name(config.team_repos[0])} Dashboard"
        if is_single_team
        else "PBL Cohort-X Mentor"
    )
    grouped_nav = _get_grouped_navigation(is_single_team)
    nav_pages = [page_key for _, items in grouped_nav for page_key, _ in items]
    st.session_state["_nav_options"] = nav_pages

    st.set_page_config(
        page_title=dashboard_title,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    apply_clean_theme()

    user: AuthenticatedUser | None = st.session_state.get("authenticated_user")
    if user is None:
        _render_login_screen(access_manager, local_store, config, dashboard_title, is_single_team)
        return

    if "active_page" not in st.session_state or st.session_state["active_page"] not in nav_pages:
        st.session_state["active_page"] = nav_pages[0]

    # ------------------------------------------------------------------
    # Enterprise Dark Navy Sidebar Navigation
    # ------------------------------------------------------------------
    with st.sidebar:
        mode_sub = (
            f"Team Workspace · {config.team_repos[0]}"
            if is_single_team
            else f"Cohort Mentor · {len(config.team_repos)} Teams"
        )
        st.markdown(
            f"<div class='pbl-brand-box'>"
            f"  <div class='pbl-brand-mark'>{lucide_icon('layers', size=17, color='#FFFFFF')}</div>"
            f"  <div style='min-width:0;'>"
            f"    <div class='pbl-brand-title'>{html.escape(dashboard_title)}</div>"
            f"    <div class='pbl-brand-sub'>{html.escape(mode_sub)}</div>"
            f"  </div>"
            f"</div>",
            unsafe_allow_html=True,
        )
        st.divider()

        active_page = st.session_state["active_page"]
        for group_label, items in grouped_nav:
            st.markdown(f"<div class='pbl-nav-group-label'>{group_label}</div>", unsafe_allow_html=True)
            for page_key, display_label in items:
                is_active = active_page == page_key
                if st.button(
                    display_label,
                    key=f"nav_btn_{page_key}",
                    type="primary" if is_active else "secondary",
                    use_container_width=True,
                ):
                    if not is_active:
                        st.session_state["active_page"] = page_key
                        st.rerun()

        st.divider()

        # Sidebar Footer: User identity, role badge, GitHub status & actions
        st.markdown(
            f"<div style='padding:0.2rem 0.25rem 0.5rem 0.25rem;'>"
            f"  <div style='font-size:0.86rem;font-weight:600;color:#FFFFFF;margin-bottom:0.3rem;'>"
            f"    {html.escape(user.display_name)}</div>"
            f"  {render_role_pill(user.role.value, dark_surface=True)}"
            f"</div>",
            unsafe_allow_html=True,
        )

        if not github_client.auth.is_configured:
            st.warning("Configure GitHub token in Secrets.")
        else:
            rl = github_client.rate_limit
            quota_pct = int((rl.remaining / rl.limit) * 100) if rl.limit else 100
            dot_color = "#16A34A" if quota_pct > 25 else ("#D97706" if quota_pct > 10 else "#DC2626")
            st.markdown(
                f"<div style='padding:0.45rem 0.6rem;background:rgba(255,255,255,0.05);"
                f"border:1px solid rgba(255,255,255,0.08);border-radius:8px;margin-bottom:0.65rem;'>"
                f"  <div style='display:flex;align-items:center;justify-content:space-between;font-size:0.72rem;color:#94A3B8;'>"
                f"    <span><span style='color:{dot_color};'>●</span> GitHub Connected</span>"
                f"    <span style='font-variant-numeric:tabular-nums;color:#E2E8F0;font-weight:600;'>{rl.remaining:,}/{rl.limit:,}</span>"
                f"  </div>"
                f"  <div style='font-size:0.69rem;color:#64748B;margin-top:2px;'>Auth: {html.escape(github_client.auth.auth_mode)}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )

        c_ref, c_out = st.columns(2)
        if c_ref.button("Sync Now", key="sidebar_sync_btn", use_container_width=True):
            github_client.clear_cache()
            st.rerun()
        if c_out.button("Sign Out", key="sidebar_logout_btn", use_container_width=True):
            local_store.log_audit_event(
                username=user.username,
                role=user.role.value,
                action="logout",
                details="User signed out.",
            )
            st.session_state.pop("authenticated_user", None)
            st.rerun()

    with st.spinner(f"Synchronizing `{', '.join(config.team_repos)}` from GitHub..."):
        evaluations = _load_authorized_team_evaluations(user, config, github_client, local_store)

    active_page = st.session_state["active_page"]
    if active_page in ("Team Workspace & Profile", "Team 16 Workspace & Profile", "Individual Team Workspace"):
        _safe_invoke_view(
            render_team_workspace_page,
            evaluations=evaluations,
            user=user,
            access_manager=access_manager,
            github_client=github_client,
            local_store=local_store,
        )
    elif active_page in ("Tasks, Progress & Live GitHub Sync", "Progress & Tasks"):
        _safe_invoke_view(
            render_tasks_progress_page,
            evaluations=evaluations,
            user=user,
            access_manager=access_manager,
            local_store=local_store,
            github_client=github_client,
            config=config,
        )
    elif active_page == "Repository Explorer":
        _safe_invoke_view(
            render_repo_explorer_page,
            evaluations=evaluations,
            github_client=github_client,
            user=user,
            access_manager=access_manager,
        )
    elif active_page in ("Reviews & Mentor Feedback", "Reviews & Feedback"):
        _safe_invoke_view(
            render_reviews_page,
            evaluations=evaluations,
            config=config,
            github_client=github_client,
            user=user,
            access_manager=access_manager,
            local_store=local_store,
        )
    elif active_page in ("Timeline & Milestones",):
        _safe_invoke_view(
            render_timeline_page,
            evaluations=evaluations,
            user=user,
            access_manager=access_manager,
            github_client=github_client,
            local_store=local_store,
        )
    elif active_page in ("Research & Competitions",):
        _safe_invoke_view(
            render_research_competitions_page,
            evaluations=evaluations,
            user=user,
            access_manager=access_manager,
        )
    elif active_page in ("Overview & Alerts", "Overview & Cohort Comparison"):
        _safe_invoke_view(
            render_overview_page,
            evaluations=evaluations,
            config=config,
            github_client=github_client,
        )
    elif active_page == "Settings & Diagnostics":
        _safe_invoke_view(
            render_settings_page,
            evaluations=evaluations,
            config=config,
            github_client=github_client,
            user=user,
            local_store=local_store,
        )


if __name__ == "__main__":
    main()
