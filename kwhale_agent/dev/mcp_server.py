"""KWhale Dev MCP server (`kwhale-dev-mcp`) — 11 focused codebase & documentation tools.

Strictly separated from the user/playlist operational MCP (`kwhale-agent-mcp`).
Designed for 128k local models (e.g., Muse Glimmer 1.5) and stronger coding agents:
- Compact tool surface (11 verb-named tools, typed inputs, actionable errors)
- Zero hardcoded host paths (portable across any local git workspace)
- Excludes `archive/`, legacy Python `kwhale-v3/server/`, and User/Playlist skills by default
"""

from __future__ import annotations

import sys
from typing import Any

from fastmcp import FastMCP

from .docs_ops import (
    docs_append_entry as _docs_append_entry,
    docs_targets_for_changes as _docs_targets_for_changes,
    docs_verify as _docs_verify,
    map_subsystem as _map_subsystem,
)
from .index import build_index, find_symbol as idx_find_symbol, search_knowledge as idx_search_knowledge, trace_endpoint as idx_trace_endpoint
from .maps import rebuild_all_maps
from .overlay import init_local_overlay as ov_init, overlay_status as ov_status
from .workspace import discover_workspace

mcp = FastMCP(
    "kwhale-dev",
    instructions=(
        "KWhale Dev Layer MCP for codebase navigation, bug diagnosis, and documentation authoring. "
        "Start with `workspace_overview` or `map_subsystem` / `trace_endpoint` / `search_knowledge` "
        "instead of blind grep across 90k+ lines of Rust and Kotlin. "
        "After changing code, call `docs_targets_for_changes`, update affected docs (or `docs_rebuild_maps`), "
        "and verify with `docs_verify`."
    ),
)


@mcp.tool()
def workspace_overview() -> dict[str, Any]:
    """Return active KWhale repos, git branches/commits, Layer 1 knowledge paths, and Layer 2 overlay status."""
    ws = discover_workspace()
    return ws.summary_dict()


@mcp.tool()
def search_knowledge(
    query: str,
    layer: str | None = None,
    include_infra_ops: bool = False,
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Search Layer 1 portable docs, dev skills, Layer 2 local overlay, and repo ADRs via local SQLite FTS5.

    query: keywords, error message, feature name, or subsystem (Russian or English)
    layer: optional filter — 'public', 'local', 'repo', or 'skill'
    include_infra_ops: include general infra-ops runbooks (default False to keep code search focused)
    limit: max chunks to return (default 8)
    """
    ws = discover_workspace()
    return idx_search_knowledge(ws, query=query, layer=layer, include_infra_ops=include_infra_ops, limit=limit)


@mcp.tool()
def find_symbol(
    query: str,
    repo: str | None = None,
    kind: str | None = None,
    tests_only: bool = False,
    limit: int = 15,
) -> list[dict[str, Any]]:
    """Locate Rust, Kotlin, Python, or Slint symbols with exact workspace-relative file path, line, and signature.

    query: symbol name or keywords (e.g., 'Media3Player', 'process_job_v3', 'HostPolicyInterceptor')
    repo: optional filter — 'server-rs', 'android', 'desktop', 'discord', or 'agent-dev'
    kind: optional filter — 'fn', 'struct', 'enum', 'trait', 'class', 'object', 'composable', 'test'
    tests_only: set True to find unit/integration tests matching query
    """
    ws = discover_workspace()
    return idx_find_symbol(ws, query=query, repo=repo, kind=kind, tests_only=tests_only, limit=limit)


@mcp.tool()
def trace_endpoint(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Trace an HTTP endpoint end-to-end: OpenAPI <-> Rust Axum route & handler <-> SQL tables touched <-> Android KwhaleApi method.

    query: HTTP path or keyword (e.g., '/v1/tracks/{id}/stream', 'refresh', 'mixes', 'share', 'playlists')
    """
    ws = discover_workspace()
    return idx_trace_endpoint(ws, query=query, limit=limit)


@mcp.tool()
def map_subsystem(name: str = "list") -> dict[str, Any]:
    """Return the compact documentation card, code paths, invariants, and test command for a KWhale subsystem.

    name: subsystem id (or 'list' to list all registered subsystems in Layer 1 + Layer 2)
    """
    ws = discover_workspace()
    return _map_subsystem(ws, name=name)


@mcp.tool()
def docs_targets_for_changes(paths: list[str] | None = None, use_git_diff: bool = True) -> dict[str, Any]:
    """Given changed file paths (or current local git diff across repos), return exact docs and auto-maps to update."""
    ws = discover_workspace()
    return _docs_targets_for_changes(ws, paths=paths, use_git_diff=use_git_diff)


@mcp.tool()
def docs_append_entry(
    kind: str,
    title: str,
    body: str,
    target_layer: str | None = None,
    symptom_area: str | None = None,
    files: list[str] | None = None,
) -> dict[str, Any]:
    """Append a structured, dated entry to the appropriate doc file with automatic public-leak protection.

    kind: one of 'symptom' (Layer 1), 'adr', 'decision', 'incident', 'connector_note' (Layer 2)
    title: concise entry title
    body: markdown body explaining root cause / decision / fix / rule
    target_layer: optional override ('public' or 'local')
    symptom_area: optional area tag for 'symptom' (e.g., 'Rust Stream', 'Android Widget')
    files: optional list of workspace-relative file paths
    """
    ws = discover_workspace()
    return _docs_append_entry(
        ws,
        kind=kind,
        title=title,
        body=body,
        target_layer=target_layer,
        symptom_area=symptom_area,
        files=files,
    )


@mcp.tool()
def docs_rebuild_maps(reindex: bool = True) -> dict[str, Any]:
    """Regenerate all deterministic `<!-- auto:... -->` repo maps (crates, routes, SQL, Android, desktop/discord) and rebuild FTS5 index."""
    ws = discover_workspace()
    res = rebuild_all_maps(ws)
    if reindex:
        res["index"] = build_index(ws)
    return res


@mcp.tool()
def docs_verify(changed_only: bool = False) -> dict[str, Any]:
    """Run documentation verification gate: frontmatter stamps, relative links, public-layer IP/secret leak guard, and route parity."""
    ws = discover_workspace()
    return _docs_verify(ws, changed_only=changed_only)


@mcp.tool()
def init_local_overlay(target_dir: str | None = None, force: bool = False) -> dict[str, Any]:
    """Scaffold or refresh the Layer 2 local overlay (private connectors + instance infra/ops/decisions) in any KWhale workspace.

    target_dir: optional relative or absolute path (defaults to workspace `docs/` or KWHALE_OVERLAY_DIR)
    force: overwrite existing overlay files (default False — preserves existing content and refreshes auto blocks)
    """
    ws = discover_workspace()
    return ov_init(ws, target_dir=target_dir, force=force)


@mcp.tool()
def overlay_status() -> dict[str, Any]:
    """Check Layer 2 local overlay completeness, remaining TODO placeholders, and whether all `kwhale-connectors-local` sources are documented."""
    ws = discover_workspace()
    return ov_status(ws)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    sys.exit(main() or 0)
