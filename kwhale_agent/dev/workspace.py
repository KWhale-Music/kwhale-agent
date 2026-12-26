"""Portable workspace discovery for KWhale Layer 1 (agent) and Layer 2 (local overlay).

Rules:
- Never persist absolute host paths in generated maps or SQLite indexes.
- All discovery works offline with local filesystem + local git only.
- Supports custom layouts via `.kwhale-workspace.toml` or environment variables:
  - `KWHALE_WORKSPACE_ROOT`
  - `KWHALE_OVERLAY_DIR`
  - `KWHALE_INDEX_PATH`
"""

from __future__ import annotations

import os
import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

DEFAULT_REPO_NAMES: dict[str, tuple[str, ...]] = {
    "agent": ("agent", "kwhale-agent"),
    "server": ("kwhale-v3", "kwhale-server", "kwhale-server-private"),
    "android": ("kwhale-android",),
    "desktop": ("kwhale-desktop",),
    "discord": ("kwhale-discord",),
}


@dataclass(frozen=True)
class WorkspaceRepo:
    role: str
    rel_path: str
    abs_path: Path
    exists: bool
    is_git: bool = False
    branch: str = ""
    commit: str = ""
    dirty_count: int = 0


@dataclass
class Workspace:
    root: Path
    agent_dir: Path
    overlay_dir: Path
    overlay_exists: bool
    index_path: Path
    repos: dict[str, WorkspaceRepo] = field(default_factory=dict)

    @property
    def knowledge_dir(self) -> Path:
        return self.agent_dir / "knowledge"

    @property
    def skills_dir(self) -> Path:
        return self.agent_dir / "skills"

    @property
    def templates_overlay_dir(self) -> Path:
        return self.agent_dir / "templates" / "overlay"

    def rel(self, path: Path) -> str:
        """Return a portable POSIX path relative to workspace root (or overlay)."""
        try:
            return path.resolve().relative_to(self.root.resolve()).as_posix()
        except ValueError:
            try:
                rel_ov = path.resolve().relative_to(self.overlay_dir.resolve()).as_posix()
                return f"overlay/{rel_ov}" if rel_ov != "." else "overlay"
            except ValueError:
                return path.name

    def resolve_rel(self, rel_path: str) -> Path:
        """Resolve a portable relative path back to an absolute Path."""
        clean = rel_path.strip().lstrip("./")
        if clean == "overlay":
            return self.overlay_dir
        if clean.startswith("overlay/"):
            return self.overlay_dir / clean[len("overlay/") :]
        return self.root / clean

    def repo_path(self, role: str) -> Path | None:
        r = self.repos.get(role)
        return r.abs_path if r and r.exists else None

    def server_rs_dir(self) -> Path | None:
        srv = self.repo_path("server")
        if not srv:
            return None
        cand = srv / "server-rs"
        return cand if cand.is_dir() else None

    def connectors_local_dir(self) -> Path | None:
        srs = self.server_rs_dir()
        if not srs:
            return None
        cand = srs / "crates" / "kwhale-connectors-local"
        return cand if cand.is_dir() else None

    def summary_dict(self) -> dict[str, Any]:
        return {
            "layer1_knowledge": self.rel(self.knowledge_dir),
            "layer1_skills": self.rel(self.skills_dir),
            "layer2_overlay": self.rel(self.overlay_dir),
            "layer2_exists": self.overlay_exists,
            "has_connectors_local": self.connectors_local_dir() is not None,
            "repos": {
                role: {
                    "path": r.rel_path,
                    "exists": r.exists,
                    "is_git": r.is_git,
                    "branch": r.branch,
                    "commit": r.commit,
                    "dirty": r.dirty_count,
                }
                for role, r in self.repos.items()
            },
        }


def _git_info(path: Path) -> tuple[bool, str, str, int]:
    if not (path / ".git").exists():
        return False, "", "", 0
    try:
        branch = subprocess.run(
            ["git", "-C", str(path), "branch", "--show-current"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        ).stdout.strip()
        commit = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        ).stdout.strip()
        status = subprocess.run(
            ["git", "-C", str(path), "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        ).stdout
        dirty = len([ln for ln in status.splitlines() if ln.strip()])
        return True, branch or "HEAD", commit, dirty
    except (OSError, subprocess.SubprocessError):
        return False, "", "", 0


def git_changed_files(ws: Workspace, include_untracked: bool = True) -> list[str]:
    """Return portable relative paths of modified/untracked files across all git repos."""
    changed: list[str] = []
    for repo in ws.repos.values():
        if not (repo.exists and repo.is_git):
            continue
        try:
            out = subprocess.run(
                ["git", "-C", str(repo.abs_path), "status", "--porcelain"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            ).stdout
            for line in out.splitlines():
                if len(line) < 4:
                    continue
                code = line[:2]
                if code == "??" and not include_untracked:
                    continue
                rel_in_repo = line[3:].strip()
                if " -> " in rel_in_repo:
                    rel_in_repo = rel_in_repo.split(" -> ", 1)[1].strip()
                rel_in_repo = rel_in_repo.strip('"')
                full = repo.abs_path / rel_in_repo
                changed.append(ws.rel(full))
        except (OSError, subprocess.SubprocessError):
            continue
    return sorted(set(changed))


def _load_workspace_config(root: Path) -> dict[str, Any]:
    for fname in (".kwhale-workspace.toml", "kwhale-workspace.toml"):
        cfg_path = root / fname
        if cfg_path.is_file():
            try:
                return tomllib.loads(cfg_path.read_text(encoding="utf-8"))
            except (OSError, tomllib.TOMLDecodeError):
                return {}
    return {}


def _find_agent_dir(start: Path) -> Path:
    # 1. Directly inside agent repo (this file lives at <agent>/kwhale_agent/dev/workspace.py)
    pkg_agent = Path(__file__).resolve().parents[2]
    if (pkg_agent / "pyproject.toml").is_file() and (pkg_agent / "kwhale_agent").is_dir():
        # Check if start itself points to another agent checkout
        for cand in (start / "agent", start / "kwhale-agent", start):
            if (cand / "kwhale_agent" / "dev").is_dir() and (cand / "pyproject.toml").is_file():
                return cand.resolve()
        return pkg_agent
    return start.resolve()


def _detect_root(start: Path, agent_dir: Path) -> Path:
    env_root = os.environ.get("KWHALE_WORKSPACE_ROOT", "").strip()
    if env_root:
        return Path(env_root).expanduser().resolve()

    # Check if start or a parent has .kwhale-workspace.toml or multiple sibling repos
    candidates = [start.resolve(), agent_dir.parent.resolve()]
    for p in list(start.resolve().parents)[:4]:
        if p not in candidates:
            candidates.append(p)

    for cand in candidates:
        if (cand / ".kwhale-workspace.toml").is_file():
            return cand
        hits = 0
        for names in DEFAULT_REPO_NAMES.values():
            if any((cand / n).is_dir() for n in names):
                hits += 1
        if hits >= 2:
            return cand

    return agent_dir.parent.resolve()


def discover_workspace(
    root: str | Path | None = None,
    overlay_dir: str | Path | None = None,
) -> Workspace:
    """Discover KWhale workspace layout portably from root/env/CWD."""
    start = Path(root).expanduser().resolve() if root else Path.cwd().resolve()
    agent_dir = _find_agent_dir(start)
    ws_root = Path(root).expanduser().resolve() if root else _detect_root(start, agent_dir)
    cfg = _load_workspace_config(ws_root)
    cfg_repos: dict[str, str] = cfg.get("repos", {}) if isinstance(cfg.get("repos"), dict) else {}

    repos: dict[str, WorkspaceRepo] = {}
    for role, defaults in DEFAULT_REPO_NAMES.items():
        chosen: Path | None = None
        if role in cfg_repos:
            p = (ws_root / cfg_repos[role]).resolve()
            if p.exists():
                chosen = p
        if chosen is None:
            for name in defaults:
                p = ws_root / name
                if p.is_dir():
                    chosen = p.resolve()
                    break
        if chosen is None and role == "agent":
            chosen = agent_dir
        if chosen is not None and chosen.exists():
            is_git, branch, commit, dirty = _git_info(chosen)
            try:
                rel = chosen.relative_to(ws_root).as_posix()
            except ValueError:
                rel = chosen.name
            repos[role] = WorkspaceRepo(
                role=role,
                rel_path=rel,
                abs_path=chosen,
                exists=True,
                is_git=is_git,
                branch=branch,
                commit=commit,
                dirty_count=dirty,
            )
        else:
            repos[role] = WorkspaceRepo(
                role=role,
                rel_path=defaults[0],
                abs_path=ws_root / defaults[0],
                exists=False,
            )

    # Layer 2 overlay directory resolution
    env_overlay = os.environ.get("KWHALE_OVERLAY_DIR", "").strip()
    if overlay_dir is not None:
        ov_path = Path(overlay_dir).expanduser()
        if not ov_path.is_absolute():
            ov_path = ws_root / ov_path
        ov_path = ov_path.resolve()
    elif env_overlay:
        ov_path = Path(env_overlay).expanduser()
        if not ov_path.is_absolute():
            ov_path = ws_root / ov_path
        ov_path = ov_path.resolve()
    elif isinstance(cfg.get("overlay_dir"), str) and cfg["overlay_dir"].strip():
        ov_path = (ws_root / cfg["overlay_dir"].strip()).resolve()
    elif (ws_root / "docs").is_dir():
        ov_path = (ws_root / "docs").resolve()
    elif (ws_root / "kwhale-local").is_dir():
        ov_path = (ws_root / "kwhale-local").resolve()
    else:
        ov_path = (ws_root / "docs").resolve()

    env_index = os.environ.get("KWHALE_INDEX_PATH", "").strip()
    if env_index:
        index_path = Path(env_index).expanduser().resolve()
    elif isinstance(cfg.get("index_path"), str) and cfg["index_path"].strip():
        index_path = (ws_root / cfg["index_path"].strip()).resolve()
    else:
        index_path = agent_dir / ".kwhale-index.sqlite"

    return Workspace(
        root=ws_root,
        agent_dir=agent_dir,
        overlay_dir=ov_path,
        overlay_exists=ov_path.is_dir(),
        index_path=index_path,
        repos=repos,
    )
