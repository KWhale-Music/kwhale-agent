"""Tests for KWhale Dev Layer (`kwhale_agent.dev`): indexer, maps, docs interface, MCP, and portability."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from kwhale_agent.dev import discover_workspace
from kwhale_agent.dev.docs_ops import (
    docs_append_entry,
    docs_targets_for_changes,
    docs_verify,
    map_subsystem,
)
from kwhale_agent.dev.index import build_index, find_symbol, search_knowledge, trace_endpoint
from kwhale_agent.dev.maps import rebuild_all_maps
from kwhale_agent.dev.mcp_server import mcp as dev_mcp
from kwhale_agent.dev.overlay import init_local_overlay, overlay_status


def _make_portable_temp_workspace(tmp_path: Path) -> Path:
    """Create a standalone, offline, local-git-only KWhale workspace simulating a fresh machine."""
    real_agent = Path(__file__).resolve().parents[1]
    ws_root = tmp_path / "kwhale-portable"
    ws_root.mkdir()

    # Copy agent knowledge, skills, templates, pyproject (without .venv/.git/.sqlite)
    agent_dst = ws_root / "agent"
    agent_dst.mkdir()
    for sub in ("knowledge", "skills", "templates", "kwhale_agent"):
        shutil.copytree(
            real_agent / sub,
            agent_dst / sub,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".kwhale-index.sqlite*"),
        )
    shutil.copy2(real_agent / "pyproject.toml", agent_dst / "pyproject.toml")
    shutil.copy2(real_agent / "README.md", agent_dst / "README.md")

    # Minimal mock Rust server-rs repo with local git
    srv = ws_root / "kwhale-v3"
    (srv / "server" / "app").mkdir(parents=True)
    (srv / "server" / "app" / "schema.sql").write_text(
        "CREATE TABLE IF NOT EXISTS tracks (\n    id BIGINT PRIMARY KEY,\n    title TEXT NOT NULL\n);\n",
        encoding="utf-8",
    )
    (srv / "server-rs" / "crates" / "kwhale-api" / "src" / "routes").mkdir(parents=True)
    (srv / "server-rs" / "crates" / "kwhale-api" / "src" / "lib.rs").write_text(
        'pub fn build_router() {\n    let v1 = Router::new().route("/health", get(routes::health::v1_health));\n}\n',
        encoding="utf-8",
    )
    (srv / "server-rs" / "crates" / "kwhale-api" / "src" / "routes" / "health.rs").write_text(
        "pub async fn v1_health() -> &'static str { \"ok\" }\n",
        encoding="utf-8",
    )
    (srv / "server-rs" / "crates" / "kwhale-connectors-local" / "src" / "sources").mkdir(parents=True)
    (srv / "server-rs" / "crates" / "kwhale-connectors-local" / "src" / "sources" / "demo.rs").write_text(
        "pub struct DemoConnector;\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "init", "-q", str(srv)], check=True)

    # Minimal mock Android repo
    and_net = ws_root / "kwhale-android" / "core" / "network" / "src" / "main" / "kotlin" / "org" / "dueattendant149" / "kwhale" / "network"
    and_net.mkdir(parents=True)
    (and_net / "KwhaleApi.kt").write_text(
        'class KwhaleApi {\n    suspend fun health() = client.get("/health", Health.serializer())\n}\n',
        encoding="utf-8",
    )
    (ws_root / "kwhale-android" / "api").mkdir(parents=True)
    (ws_root / "kwhale-android" / "api" / "openapi.yaml").write_text(
        "paths:\n  /health:\n    get:\n      operationId: getHealth\n",
        encoding="utf-8",
    )
    return ws_root


def test_portable_clean_machine_init_overlay_index_and_verify(tmp_path: Path) -> None:
    """Simulates a clean machine with only local git: init-overlay -> rebuild-maps -> index -> verify."""
    ws_root = _make_portable_temp_workspace(tmp_path)
    ov_dir = ws_root / "kwhale-local"
    ws = discover_workspace(root=ws_root, overlay_dir=ov_dir)
    assert not ws.overlay_exists

    # 1. Initialize Layer 2 overlay
    init_res = init_local_overlay(ws, target_dir=ov_dir)
    assert init_res["ok"] is True
    assert init_res["detected"]["local_connectors_count"] == 1
    assert (ov_dir / "overlay-manifest.yaml").is_file()
    assert (ov_dir / "connectors-local" / "CONNECTORS_LOCAL.md").is_file()

    # Re-discover now that overlay exists
    ws = discover_workspace(root=ws_root, overlay_dir=ov_dir)
    assert ws.overlay_exists

    # 2. Rebuild maps + FTS5 index
    maps_res = rebuild_all_maps(ws)
    assert len(maps_res["maps_written"]) == 5
    stats = build_index(ws)
    assert stats["symbols"] >= 3
    assert stats["routes"] >= 1
    assert stats["sql_tables"] == 1

    # 3. Verify passes with 0 errors and 0 public leaks
    ver = docs_verify(ws)
    assert ver["ok"] is True, f"verify errors: {ver['errors']}"
    assert ver["error_count"] == 0

    # 4. Overlay status detects `demo` connector as documented via auto table
    st = overlay_status(ws)
    assert st["exists"] is True
    assert "demo" in st["disk_local_connectors"]
    assert st["undocumented_local_connectors"] == []

    # 5. End-to-end trace finds Rust + OpenAPI + Android in 1 call
    traced = trace_endpoint(ws, "/v1/health")
    assert len(traced) == 1
    assert traced[0]["rust_handler"] == "routes::health::v1_health"
    assert traced[0]["openapi_op"] == "getHealth"
    assert traced[0]["android_method"] == "KwhaleApi.health"

    # 6. User/Playlist skills (`domain: user`) are excluded from dev knowledge search
    user_hits = search_knowledge(ws, "kwhale-ops playlist import")
    assert all("kwhale-ops" not in h["path"] for h in user_hits)


def test_docs_append_and_public_leak_guard(tmp_path: Path) -> None:
    ws_root = _make_portable_temp_workspace(tmp_path)
    ov_dir = ws_root / "docs"
    ws = discover_workspace(root=ws_root, overlay_dir=ov_dir)
    init_local_overlay(ws, target_dir=ov_dir)
    ws = discover_workspace(root=ws_root, overlay_dir=ov_dir)

    # Refuses private IP in public Layer 1
    bad = docs_append_entry(
        ws,
        kind="symptom",
        title="Leak test",
        body="Server runs on 192.168.1.119",
        target_layer="public",
    )
    assert bad["ok"] is False
    assert "private_lan_ip" in bad["error"]

    # Allows clean symptom in Layer 1
    good_l1 = docs_append_entry(
        ws,
        kind="symptom",
        title="Range boundary off-by-one",
        body="Check parse_single_range inclusive end byte.",
        symptom_area="Rust Stream",
        files=["kwhale-v3/server-rs/crates/kwhale-media/src/stream.rs"],
    )
    assert good_l1["ok"] is True
    assert good_l1["layer"] == "public"

    # Allows private IP in Layer 2 incident
    good_l2 = docs_append_entry(
        ws,
        kind="incident",
        title="Edge 502 on test host",
        body="Host 192.168.1.119 Caddy disconnected from kwhale_default.",
    )
    assert good_l2["ok"] is True
    assert good_l2["layer"] == "local"

    # Public leak scan catches injected absolute path in Layer 1
    (ws.knowledge_dir / "bad-leak.md").write_text(
        "---\nverified_at: 2026-12-26\nowns: test\nbreaks_if: test\nlayer: public\ndoc_type: doc\n---\n/var/home/someone/secret\n",
        encoding="utf-8",
    )
    ver = docs_verify(ws)
    assert ver["ok"] is False
    assert any("hardcoded_linux_home" in e for e in ver["errors"])


def test_docs_targets_for_changes_maps_rust_and_android(tmp_path: Path) -> None:
    ws_root = _make_portable_temp_workspace(tmp_path)
    ws = discover_workspace(root=ws_root)
    res = docs_targets_for_changes(
        ws,
        paths=[
            "kwhale-v3/server-rs/crates/kwhale-api/src/routes/stream.rs",
            "kwhale-android/core/network/src/main/kotlin/org/dueattendant149/kwhale/network/Interceptors.kt",
        ],
        use_git_diff=False,
    )
    docs = {t["doc"] for t in res["targets"]}
    assert "agent/knowledge/rust/api-routes.md" in docs
    assert "agent/knowledge/android/network-auth.md" in docs
    assert res["needs_rebuild_maps"] is True


def test_real_workspace_verify_and_subsystem_lookup() -> None:
    """Runs against the live workspace when sibling repos are present."""
    ws = discover_workspace()
    ver = docs_verify(ws)
    assert ver["ok"] is True, f"Live docs_verify failed: {ver['errors']}"
    assert ver["error_count"] == 0

    sub = map_subsystem(ws, "rust-replacement")
    assert sub["subsystem"] == "rust-replacement"
    assert "gigaam_ffi.rs" in sub["doc_content"]

    syms = find_symbol(ws, "Media3Player", repo="android")
    if ws.repo_path("android"):
        assert any(s["name"] == "Media3Player" for s in syms)
        # Regression check: Android `data/` package must NOT be skipped!
        rep_syms = find_symbol(ws, "ReplacedTrackStore", repo="android")
        assert any(s["name"] == "ReplacedTrackStore" for s in rep_syms)

    # Regression check: mixed English/Russian multi-term search falls back to OR BM25
    hits = search_knowledge(ws, "GC playlist_tracks pin")
    assert len(hits) >= 1


@pytest.mark.asyncio
async def test_dev_mcp_registers_11_tools_and_excludes_user_tools() -> None:
    tools = await dev_mcp.list_tools()
    names = {t.name for t in tools}
    expected = {
        "workspace_overview",
        "search_knowledge",
        "find_symbol",
        "trace_endpoint",
        "map_subsystem",
        "docs_targets_for_changes",
        "docs_append_entry",
        "docs_rebuild_maps",
        "docs_verify",
        "init_local_overlay",
        "overlay_status",
    }
    assert names == expected
    # Confirm zero playlist/user MCP tools leaked into kwhale-dev-mcp
    assert "import_playlist_to_profile" not in names
    assert "login" not in names
