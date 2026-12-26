"""CLI entrypoint `kwhale-dev` — 1:1 parity with `kwhale-dev-mcp`.

Usable by any local/cloud agent or human without MCP, using pure local git + SQLite FTS5.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from .docs_ops import docs_append_entry, docs_targets_for_changes, docs_verify, map_subsystem
from .index import build_index, find_symbol, search_knowledge, trace_endpoint
from .maps import rebuild_all_maps
from .overlay import init_local_overlay, overlay_status
from .workspace import discover_workspace


def _print(data: Any) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="kwhale-dev",
        description="KWhale Dev Layer CLI: codebase index, repo maps, endpoint tracing, docs interface, Layer 2 overlay.",
    )
    parser.add_argument("--root", help="Workspace root directory (auto-discovered if omitted)")
    parser.add_argument("--overlay", help="Layer 2 overlay directory (auto-discovered if omitted)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("overview", help="Show workspace repos, branches, Layer 1 & Layer 2 status")

    p_idx = sub.add_parser("index", help="Rebuild local SQLite FTS5 code + docs index")
    p_idx.add_argument("--include-legacy", action="store_true", help="Include archive/ docs and user skills")

    p_search = sub.add_parser("search", help="FTS5 search across Layer 1 knowledge, dev skills, Layer 2 overlay")
    p_search.add_argument("query")
    p_search.add_argument("--layer", choices=["public", "local", "repo", "skill"])
    p_search.add_argument("--include-infra-ops", action="store_true")
    p_search.add_argument("--limit", type=int, default=8)

    p_sym = sub.add_parser("symbol", help="Find Rust/Kotlin/Python/Slint symbols by name or keyword")
    p_sym.add_argument("query")
    p_sym.add_argument("--repo", choices=["server-rs", "android", "desktop", "discord", "agent-dev"])
    p_sym.add_argument("--kind")
    p_sym.add_argument("--tests-only", action="store_true")
    p_sym.add_argument("--limit", type=int, default=15)

    p_trace = sub.add_parser("trace", help="Trace HTTP endpoint end-to-end: OpenAPI <-> Rust Axum <-> SQL <-> Android")
    p_trace.add_argument("query")
    p_trace.add_argument("--limit", type=int, default=10)

    p_sub = sub.add_parser("subsystem", help="Return subsystem card, code paths, invariants, and test command")
    p_sub.add_argument("name", nargs="?", default="list")

    p_maps = sub.add_parser("rebuild-maps", help="Regenerate auto maps in Layer 1 & refresh auto blocks, then reindex")
    p_maps.add_argument("--no-index", action="store_true")

    p_tgt = sub.add_parser("targets", help="Show docs to update for current git diff or explicit file paths")
    p_tgt.add_argument("paths", nargs="*")
    p_tgt.add_argument("--no-git", action="store_true")

    p_app = sub.add_parser("append", help="Append structured entry (symptom, adr, decision, incident, connector_note)")
    p_app.add_argument("--kind", required=True, choices=["symptom", "adr", "decision", "incident", "connector_note"])
    p_app.add_argument("--title", required=True)
    p_app.add_argument("--body", required=True)
    p_app.add_argument("--layer", choices=["public", "local"])
    p_app.add_argument("--area")
    p_app.add_argument("--files", nargs="*")

    p_ver = sub.add_parser("verify", help="Verify docs frontmatter, links, public leak guard, and route parity")
    p_ver.add_argument("--changed", action="store_true")

    p_init = sub.add_parser("init-overlay", help="Scaffold or refresh Layer 2 local overlay in this instance")
    p_init.add_argument("--dir", dest="target_dir", help="Target directory for Layer 2 overlay")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing overlay files")

    sub.add_parser("overlay-status", help="Inspect Layer 2 overlay completeness and connectors-local sync")

    args = parser.parse_args(argv)
    ws = discover_workspace(root=args.root, overlay_dir=args.overlay)

    if args.cmd == "overview":
        _print(ws.summary_dict())
        return 0
    if args.cmd == "index":
        _print(build_index(ws, include_legacy=args.include_legacy))
        return 0
    if args.cmd == "search":
        _print(search_knowledge(ws, args.query, layer=args.layer, include_infra_ops=args.include_infra_ops, limit=args.limit))
        return 0
    if args.cmd == "symbol":
        _print(find_symbol(ws, args.query, repo=args.repo, kind=args.kind, tests_only=args.tests_only, limit=args.limit))
        return 0
    if args.cmd == "trace":
        _print(trace_endpoint(ws, args.query, limit=args.limit))
        return 0
    if args.cmd == "subsystem":
        _print(map_subsystem(ws, args.name))
        return 0
    if args.cmd == "rebuild-maps":
        res = rebuild_all_maps(ws)
        if not args.no_index:
            res["index"] = build_index(ws)
        _print(res)
        return 0
    if args.cmd == "targets":
        _print(docs_targets_for_changes(ws, paths=args.paths, use_git_diff=not args.no_git))
        return 0
    if args.cmd == "append":
        res = docs_append_entry(
            ws,
            kind=args.kind,
            title=args.title,
            body=args.body,
            target_layer=args.layer,
            symptom_area=args.area,
            files=args.files,
        )
        _print(res)
        return 0 if res.get("ok") else 1
    if args.cmd == "verify":
        res = docs_verify(ws, changed_only=args.changed)
        _print(res)
        return 0 if res.get("ok") else 1
    if args.cmd == "init-overlay":
        res = init_local_overlay(ws, target_dir=args.target_dir, force=args.force)
        _print(res)
        return 0 if res.get("ok") else 1
    if args.cmd == "overlay-status":
        _print(overlay_status(ws))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
