"""Portable Layer 2 (Local Instance Overlay) scaffolder and status checker.

Enables ANY KWhale instance (even on a brand-new machine with local git only) to initialize
a standardized Layer 2 overlay documenting:
- Private/local connectors (`kwhale-connectors-local` or `connectors.d/*.toml`)
- Instance infrastructure (reverse proxy, edge/TLS, compose/systemd, GPU/Vulkan)
- Operations & disaster recovery (`kwhale-cli`, backups, restore)
- Instance-specific build/release details
- Local decisions & incident log
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .maps import render_connectors_local_block, replace_auto_block
from .workspace import Workspace

OVERLAY_FILES = (
    "README.md",
    "overlay-manifest.yaml",
    "connectors-local/CONNECTORS_LOCAL.md",
    "infra/EDGE_INFRASTRUCTURE.md",
    "infra/OPS_AND_RECOVERY.md",
    "infra/BUILD_AND_RELEASES.md",
    "decisions/DECISIONS_AND_INCIDENTS.md",
)


def _detect_instance_facts(ws: Workspace) -> dict[str, Any]:
    """Inspect local filesystem (no network) to populate accurate defaults in new overlays."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    repos_found = [role for role, r in ws.repos.items() if r.exists]

    # Detect local connectors
    cl = ws.connectors_local_dir()
    local_sources: list[str] = []
    if cl and (cl / "src" / "sources").is_dir():
        local_sources = sorted(p.stem for p in (cl / "src" / "sources").glob("*.rs") if p.name != "mod.rs")

    # Detect compose / kwhale.toml files
    compose_files: list[str] = []
    srv = ws.repo_path("server")
    if srv:
        for cand in (
            srv / "server-rs" / "docker-compose.rust.yml",
            srv / "server-rs" / "docker-compose.shadow.yml",
            srv / "docker-compose.yml",
            srv / "kwhale.toml",
        ):
            if cand.is_file():
                compose_files.append(ws.rel(cand))

    return {
        "today": today,
        "repos_found": ", ".join(repos_found) or "none",
        "local_sources_list": ", ".join(local_sources) if local_sources else "none detected",
        "local_sources_count": str(len(local_sources)),
        "compose_files_list": "\n".join(f"- `{c}`" for c in compose_files) or "- _(none detected yet)_",
        "overlay_rel": ws.rel(ws.overlay_dir),
    }


def _render_template(template_text: str, facts: dict[str, Any], ws: Workspace) -> str:
    out = template_text
    for k, v in facts.items():
        out = out.replace(f"{{{{{k}}}}}", str(v))
    out, _ = replace_auto_block(out, "connectors_local_table", render_connectors_local_block(ws))
    return out


def init_local_overlay(
    ws: Workspace,
    target_dir: str | Path | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Initialize or refresh Layer 2 overlay files from `agent/templates/overlay/`.

    - Existing files are preserved unless `force=True` (only `<!-- auto:... -->` blocks are refreshed).
    - Never writes absolute host paths into generated overlay files.
    """
    dest = Path(target_dir).expanduser().resolve() if target_dir else ws.overlay_dir
    templates_dir = ws.templates_overlay_dir
    if not templates_dir.is_dir():
        return {
            "ok": False,
            "error": f"Overlay templates missing at {ws.rel(templates_dir)}",
        }

    dest.mkdir(parents=True, exist_ok=True)
    # Build a temporary workspace view pointing to dest so relative links & facts match
    ws_view = Workspace(
        root=ws.root,
        agent_dir=ws.agent_dir,
        overlay_dir=dest,
        overlay_exists=True,
        index_path=ws.index_path,
        repos=ws.repos,
    )
    facts = _detect_instance_facts(ws_view)

    created: list[str] = []
    skipped: list[str] = []
    refreshed: list[str] = []

    for rel in OVERLAY_FILES:
        tpl_path = templates_dir / rel
        if not tpl_path.is_file():
            continue
        out_path = dest / rel
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if out_path.exists() and not force:
            orig = out_path.read_text(encoding="utf-8", errors="replace")
            updated, did = replace_auto_block(
                orig, "connectors_local_table", render_connectors_local_block(ws_view)
            )
            if did:
                out_path.write_text(updated, encoding="utf-8")
                refreshed.append(ws_view.rel(out_path))
            else:
                skipped.append(ws_view.rel(out_path))
            continue
        rendered = _render_template(tpl_path.read_text(encoding="utf-8"), facts, ws_view)
        out_path.write_text(rendered, encoding="utf-8")
        created.append(ws_view.rel(out_path))

    # Write portable `.kwhale-workspace.toml` suggestion if overlay is non-default
    rel_dest = os.path.relpath(dest, ws.root).replace("\\", "/")
    return {
        "ok": True,
        "overlay_dir": rel_dest,
        "created": created,
        "refreshed": refreshed,
        "skipped_existing": skipped,
        "detected": {
            "repos": facts["repos_found"],
            "local_connectors_count": int(facts["local_sources_count"]),
        },
        "next_step": "Fill any TODO placeholders in the overlay files, then run `kwhale-dev index && kwhale-dev verify`.",
    }


def overlay_status(ws: Workspace) -> dict[str, Any]:
    """Inspect Layer 2 overlay completeness, TODO placeholders, and connectors-local sync."""
    if not ws.overlay_exists:
        return {
            "exists": False,
            "overlay_dir": ws.rel(ws.overlay_dir),
            "hint": "Run `kwhale-dev init-overlay` to create Layer 2 for this instance.",
        }

    file_report: list[dict[str, Any]] = []
    todo_total = 0
    for rel in OVERLAY_FILES:
        p = ws.overlay_dir / rel
        if not p.is_file():
            file_report.append({"file": rel, "exists": False, "todos": 0})
            continue
        txt = p.read_text(encoding="utf-8", errors="replace")
        todos = txt.count("TODO:")
        todo_total += todos
        file_report.append({"file": rel, "exists": True, "lines": len(txt.splitlines()), "todos": todos})

    cl = ws.connectors_local_dir()
    disk_sources = (
        sorted(p.stem for p in (cl / "src" / "sources").glob("*.rs") if p.name != "mod.rs")
        if cl and (cl / "src" / "sources").is_dir()
        else []
    )
    cl_doc = ws.overlay_dir / "connectors-local" / "CONNECTORS_LOCAL.md"
    undocumented_sources: list[str] = []
    if cl_doc.is_file() and disk_sources:
        cl_txt = cl_doc.read_text(encoding="utf-8", errors="replace").lower()
        undocumented_sources = [s for s in disk_sources if s.lower() not in cl_txt]

    return {
        "exists": True,
        "overlay_dir": ws.rel(ws.overlay_dir),
        "todo_count": todo_total,
        "files": file_report,
        "disk_local_connectors": disk_sources,
        "undocumented_local_connectors": undocumented_sources,
    }
