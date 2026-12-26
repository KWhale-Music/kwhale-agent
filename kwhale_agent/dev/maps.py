"""Deterministic repo-map generator and `<!-- auto:start:<id> -->` block updater.

Generates compact, scannable maps inside Layer 1 (`agent/knowledge/maps/`):
- `rust-crates.md` (excludes gitignored `kwhale-connectors-local` from Layer 1!)
- `api-routes.md` (Axum <-> OpenAPI <-> Android KwhaleApi matrix)
- `db-schema.md` (PostgreSQL tables grouped by domain from `schema.sql`)
- `android-modules.md` (5 Gradle modules, screens, sheets, widgets, network/player, tests)
- `desktop-discord.md` (overview maps for `kwhale-desktop` & `kwhale-discord`)

And refreshes any `<!-- auto:start:<block_id> --> ... <!-- auto:end:<block_id> -->` blocks
in Layer 1 and (when present) Layer 2 (e.g. `connectors_local_table`).
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .extractors import (
    SKIP_DIRS,
    extract_all_routes,
    extract_sql_tables,
)
from .workspace import Workspace


def _count_lines(path: Path) -> int:
    try:
        with path.open("rb") as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _stamp_header(ws: Workspace, owns: str, breaks_if: str, doc_type: str = "map") -> str:
    parts = [_today()]
    for role in ("server", "android", "desktop", "discord", "agent"):
        r = ws.repos.get(role)
        if r and r.exists and r.commit:
            parts.append(f"{role} {r.commit}")
    verified = " · ".join(parts)
    return (
        f"---\n"
        f"verified_at: {verified}\n"
        f"owns: {owns}\n"
        f"breaks_if: {breaks_if}\n"
        f"layer: public\n"
        f"doc_type: {doc_type}\n"
        f"---\n\n"
    )


def render_rust_crates_block(ws: Workspace) -> str:
    srs = ws.server_rs_dir()
    if not srs:
        return "_`kwhale-v3/server-rs` not present in this workspace._\n"
    crates_dir = srs / "crates"
    lines = [
        "| Crate | Files | LOC | Key source files | Tests |",
        "|---|---:|---:|---|---|",
    ]
    for cdir in sorted(p for p in crates_dir.iterdir() if p.is_dir()):
        if cdir.name == "kwhale-connectors-local":
            continue  # Private/gitignored -> belongs exclusively in Layer 2!
        src_files: list[str] = []
        test_files: list[str] = []
        loc = 0
        for dp, dns, fns in os.walk(cdir):
            dns[:] = sorted(d for d in dns if d not in SKIP_DIRS)
            for fn in sorted(fns):
                if not fn.endswith(".rs"):
                    continue
                fp = Path(dp) / fn
                loc += _count_lines(fp)
                rel = fp.relative_to(cdir).as_posix()
                if rel.startswith("tests/"):
                    test_files.append(f"`{rel}`")
                else:
                    src_files.append(rel.removeprefix("src/"))
        sample = ", ".join(f"`{f}`" for f in src_files[:7])
        if len(src_files) > 7:
            sample += f" (+{len(src_files) - 7})"
        tests_str = ", ".join(test_files) if test_files else "inline `#[cfg(test)]`"
        lines.append(f"| `{cdir.name}` | {len(src_files) + len(test_files)} | {loc} | {sample} | {tests_str} |")

    dsp = srs / "dsp" / "kwhale_dsp.py"
    if dsp.is_file():
        lines.append(
            f"| `dsp` (sidecar) | 1 | {_count_lines(dsp)} | `dsp/kwhale_dsp.py` (Essentia BPM/energy/valence) | — |"
        )
    return "\n".join(lines) + "\n"


def render_api_routes_block(ws: Workspace) -> str:
    routes = extract_all_routes(ws)
    if not routes:
        return "_No Axum routes found in this workspace._\n"
    groups = [
        ("v1", "Public Core API (`/v1`)"),
        ("admin_api", "Admin API (`/admin/api`)"),
        ("share", "Public Share Pages (`/share`)"),
        ("embed", "Public Embed Widgets (`/share/embed`)"),
        ("root", "Root / Health / Admin UI"),
    ]
    out: list[str] = []
    for grp_key, title in groups:
        subset = [r for r in routes if r.router_group == grp_key]
        if not subset:
            continue
        out.append(f"### {title} ({len(subset)} routes)\n")
        out.append("| Method | Path | Rust Handler | Location | Android `KwhaleApi` |")
        out.append("|---|---|---|---|---|")
        for r in subset:
            loc = f"`{r.rust_file}:{r.rust_line}`" if r.rust_file else "—"
            and_col = f"`{r.android_method}` (:{r.android_line})" if r.android_method else "—"
            out.append(f"| `{r.method}` | `{r.path}` | `{r.rust_handler}` | {loc} | {and_col} |")
        out.append("")
    return "\n".join(out)


def render_db_schema_block(ws: Workspace) -> str:
    tables = extract_sql_tables(ws)
    if not tables:
        return "_`kwhale-v3/server/app/schema.sql` not found in this workspace._\n"
    lines = [
        "Canonical DDL: `kwhale-v3/server/app/schema.sql` (embedded at compile time into `kwhale-db/src/schema.rs` via `include_str!`).\n",
        "| Object | Kind | Line | Key columns |",
        "|---|---|---:|---|",
    ]
    for t in tables:
        cols = ", ".join(f"`{c.split(':')[0]}`" for c in t.columns[:6])
        if len(t.columns) > 6:
            cols += f" (+{len(t.columns) - 6})"
        lines.append(f"| `{t.name}` | {t.kind} | {t.line} | {cols or '—'} |")
    return "\n".join(lines) + "\n"


def render_android_modules_block(ws: Workspace) -> str:
    android = ws.repo_path("android")
    if not android:
        return "_`kwhale-android` not present in this workspace._\n"
    out: list[str] = []
    out.append("| Gradle module | Main `.kt` | LOC | Packages / focus |")
    out.append("|---|---:|---:|---|")
    for mod in ("core/model", "core/network", "core/player", "core/design", "app"):
        mdir = android / mod / "src" / "main"
        if not mdir.is_dir():
            continue
        files: list[Path] = []
        pkgs: set[str] = set()
        for dp, dns, fns in os.walk(mdir):
            dns[:] = sorted(d for d in dns if d not in SKIP_DIRS)
            for fn in sorted(fns):
                if fn.endswith(".kt"):
                    fp = Path(dp) / fn
                    files.append(fp)
                    rel = fp.parent.relative_to(mdir).as_posix()
                    short_pkg = rel.split("org/dueattendant149/kwhale/")[-1]
                    pkgs.add(short_pkg or "root")
        loc = sum(_count_lines(f) for f in files)
        out.append(f"| `:{mod.replace('/', ':')}` | {len(files)} | {loc} | {', '.join(f'`{p}`' for p in sorted(pkgs))} |")

    out.append("\n### Key App Files (`:app`)\n")
    app_groups = [
        ("Player & Cache", "app/src/main/java/org/dueattendant149/kwhale/player"),
        ("Data & Offline", "app/src/main/java/org/dueattendant149/kwhale/data"),
        ("Downloads", "app/src/main/java/org/dueattendant149/kwhale/download"),
        ("Glance Widget", "app/src/main/java/org/dueattendant149/kwhale/widget"),
        ("Screens", "app/src/main/java/org/dueattendant149/kwhale/ui/screens"),
        ("Sheets", "app/src/main/java/org/dueattendant149/kwhale/ui/sheets"),
        ("Player UI & Components", "app/src/main/java/org/dueattendant149/kwhale/ui/components"),
    ]
    for title, rel_dir in app_groups:
        d = android / rel_dir
        if not d.is_dir():
            continue
        kts = sorted(f.name for f in d.glob("*.kt"))
        out.append(f"- **{title}** (`{rel_dir}/`): " + ", ".join(f"`{k}`" for k in kts))

    out.append("\n### Unit Tests\n")
    tests: list[str] = []
    for dp, dns, fns in os.walk(android):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS)
        if "/src/test/" in dp:
            for fn in sorted(fns):
                if fn.endswith(".kt"):
                    tests.append(Path(dp, fn).relative_to(android).as_posix())
    for t in sorted(tests):
        out.append(f"- `{t}`")
    return "\n".join(out) + "\n"


def render_desktop_discord_block(ws: Workspace) -> str:
    out: list[str] = []
    desk = ws.repo_path("desktop")
    out.append("### `kwhale-desktop` (Linux Rust + Slint / Adwaita / Qt)\n")
    if desk and (desk / "crates").is_dir():
        out.append("| Crate | Files | LOC | Notable files |")
        out.append("|---|---:|---:|---|")
        for cdir in sorted(p for p in (desk / "crates").iterdir() if p.is_dir()):
            fs = [
                Path(dp) / fn
                for dp, dns, fns in os.walk(cdir)
                for fn in sorted(fns)
                if fn.endswith((".rs", ".slint"))
            ]
            loc = sum(_count_lines(f) for f in fs)
            sample = ", ".join(f"`{f.relative_to(cdir).as_posix()}`" for f in fs[:5])
            out.append(f"| `{cdir.name}` | {len(fs)} | {loc} | {sample} |")
    else:
        out.append("_`kwhale-desktop` not present in this workspace._")

    disc = ws.repo_path("discord")
    out.append("\n### `kwhale-discord` (Discord Bot + Lavalink/Voice)\n")
    if disc and (disc / "kwhale_discord").is_dir():
        out.append("| Module | LOC |")
        out.append("|---|---:|")
        for fp in sorted((disc / "kwhale_discord").rglob("*.py")):
            rel = fp.relative_to(disc).as_posix()
            out.append(f"| `{rel}` | {_count_lines(fp)} |")
    else:
        out.append("_`kwhale-discord` not present in this workspace._")
    return "\n".join(out) + "\n"


def render_connectors_local_block(ws: Workspace) -> str:
    """For Layer 2 ONLY — lists files discovered in gitignored `kwhale-connectors-local`."""
    cl = ws.connectors_local_dir()
    if not cl:
        return "_`kwhale-connectors-local` is not present in this instance (public-only or external `connectors.d/*.toml` setup)._\n"
    lines = [
        "| File | Kind | LOC | Primary struct / purpose |",
        "|---|---|---:|---|",
    ]
    for sub, kind in (("src/sources", "source"), ("src/helpers", "helper")):
        sdir = cl / sub
        if not sdir.is_dir():
            continue
        for fp in sorted(sdir.glob("*.rs")):
            if fp.name == "mod.rs":
                continue
            txt = fp.read_text(encoding="utf-8", errors="replace")
            structs = re.findall(r"pub struct (\w+)", txt)
            rel = ws.rel(fp)
            lines.append(f"| `{rel}` | {kind} | {_count_lines(fp)} | `{', '.join(structs) if structs else fp.stem}` |")
    return "\n".join(lines) + "\n"


def replace_auto_block(text: str, block_id: str, new_body: str) -> tuple[str, bool]:
    """Replace content between `<!-- auto:start:<id> -->` and `<!-- auto:end:<id> -->`."""
    pattern = re.compile(
        rf"(<!--\s*auto:start:{re.escape(block_id)}\s*-->\n)(.*?)(\n<!--\s*auto:end:{re.escape(block_id)}\s*-->)",
        re.S,
    )
    if not pattern.search(text):
        return text, False
    updated = pattern.sub(rf"\g<1>{new_body.rstrip()}\g<3>", text)
    return updated, updated != text


def rebuild_all_maps(ws: Workspace) -> dict[str, Any]:
    """Regenerate Layer 1 `agent/knowledge/maps/*.md` and refresh `<!-- auto:... -->` blocks."""
    maps_dir = ws.knowledge_dir / "maps"
    maps_dir.mkdir(parents=True, exist_ok=True)

    blocks_public: dict[str, str] = {
        "rust_crates": render_rust_crates_block(ws),
        "api_routes": render_api_routes_block(ws),
        "db_schema": render_db_schema_block(ws),
        "android_modules": render_android_modules_block(ws),
        "desktop_discord": render_desktop_discord_block(ws),
    }

    map_specs = [
        (
            "rust-crates.md",
            "kwhale-v3/server-rs/crates/* (public crates + dsp)",
            "добавляется или переименовывается Rust-крейт или бинарь в server-rs",
            "Auto-Generated Map: Rust Backend Crates (`kwhale-v3/server-rs`)",
            "rust_crates",
        ),
        (
            "api-routes.md",
            "kwhale-v3/server-rs/crates/kwhale-api/src/lib.rs, kwhale-android/api/openapi.yaml, KwhaleApi.kt",
            "добавляется, удаляется или переименовывается HTTP-роут в Axum или метод в KwhaleApi",
            "Auto-Generated Map: HTTP Routes (Axum ↔ OpenAPI ↔ Android)",
            "api_routes",
        ),
        (
            "db-schema.md",
            "kwhale-v3/server/app/schema.sql, kwhale-v3/server-rs/crates/kwhale-db/src/schema.rs",
            "добавляется таблица, колонка или materialized view в schema.sql",
            "Auto-Generated Map: PostgreSQL Schema (`schema.sql`)",
            "db_schema",
        ),
        (
            "android-modules.md",
            "kwhale-android/{core,app}/src/**",
            "добавляется модуль, экран, sheet, виджет или юнит-тест в kwhale-android",
            "Auto-Generated Map: Android Modules, Screens & Tests (`0.1.32+`)",
            "android_modules",
        ),
        (
            "desktop-discord.md",
            "kwhale-desktop/crates/**, kwhale-discord/kwhale_discord/**",
            "меняется состав крейтов desktop или модулей discord-бота",
            "Auto-Generated Map: Desktop & Discord Overview",
            "desktop_discord",
        ),
    ]

    written: list[str] = []
    for fname, owns, breaks_if, title, bid in map_specs:
        content = (
            _stamp_header(ws, owns=owns, breaks_if=breaks_if, doc_type="map")
            + f"# {title}\n\n"
            + "> Generated deterministically by `kwhale-dev rebuild-maps`. Do not edit inside `auto` markers.\n\n"
            + f"<!-- auto:start:{bid} -->\n"
            + blocks_public[bid].rstrip()
            + f"\n<!-- auto:end:{bid} -->\n"
        )
        fpath = maps_dir / fname
        fpath.write_text(content, encoding="utf-8")
        written.append(ws.rel(fpath))

    # Refresh any inline auto blocks in Layer 1 & Layer 2 docs
    refreshed: list[str] = []
    all_blocks = {**blocks_public, "connectors_local_table": render_connectors_local_block(ws)}
    scan_roots = [ws.knowledge_dir]
    if ws.overlay_exists:
        scan_roots.append(ws.overlay_dir)
    for root in scan_roots:
        if not root.is_dir():
            continue
        for md in sorted(root.rglob("*.md")):
            if "archive" in md.parts or md.parent == maps_dir:
                continue
            orig = md.read_text(encoding="utf-8", errors="replace")
            cur = orig
            changed = False
            for bid, body in all_blocks.items():
                if bid == "connectors_local_table" and root == ws.knowledge_dir:
                    continue  # Never inject private local connectors into Layer 1
                cur, did = replace_auto_block(cur, bid, body)
                changed = changed or did
            if changed:
                md.write_text(cur, encoding="utf-8")
                refreshed.append(ws.rel(md))

    return {"maps_written": written, "inline_blocks_refreshed": refreshed}
