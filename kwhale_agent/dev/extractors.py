"""Deterministic code, route, SQL, OpenAPI, and markdown extractors (zero native deps).

Covers:
- Rust (`kwhale-v3/server-rs/crates/*`, `kwhale-desktop/crates/*`)
- Axum HTTP routes (`kwhale-api/src/lib.rs`)
- PostgreSQL DDL (`kwhale-v3/server/app/schema.sql` embedded by `kwhale-db`)
- OpenAPI (`kwhale-android/api/openapi.yaml`)
- Android Kotlin (`kwhale-android/{core/*,app}`) + `KwhaleApi.kt` client calls
- Discord Python (`kwhale-discord/kwhale_discord`)
- Markdown knowledge docs (frontmatter + headings + sections)
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .workspace import Workspace

SKIP_DIRS = {
    ".git",
    "target",
    "build",
    ".gradle",
    ".kotlin",
    ".venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    "client_NOT_USE",
}


@dataclass(frozen=True)
class SymbolRecord:
    repo: str
    layer: str  # "public" | "local"
    lang: str  # "rust" | "kotlin" | "python" | "slint"
    module: str
    kind: str  # "fn" | "struct" | "enum" | "trait" | "class" | "object" | "interface" | "composable" | "test" | "component"
    name: str
    signature: str
    path: str
    line: int
    is_test: bool = False


@dataclass(frozen=True)
class RouteRecord:
    method: str
    path: str
    norm_path: str
    router_group: str  # "v1" | "admin_api" | "share" | "embed" | "root"
    rust_handler: str = ""
    rust_file: str = ""
    rust_line: int = 0
    openapi_op: str = ""
    openapi_line: int = 0
    android_method: str = ""
    android_line: int = 0


@dataclass(frozen=True)
class SqlTableRecord:
    name: str
    kind: str  # "table" | "materialized_view"
    columns: list[str]
    path: str
    line: int


@dataclass(frozen=True)
class DocChunk:
    layer: str  # "public" | "local" | "repo" | "skill"
    doc_type: str
    scope: str
    path: str
    heading: str
    body: str
    line: int
    frontmatter: dict[str, Any] = field(default_factory=dict)


def normalize_route_path(path: str) -> str:
    """Normalize `/v1/tracks/{trackId}/stream` and `/v1/tracks/{id}/stream` to `/v1/tracks/{}/stream`."""
    p = path.strip()
    if not p.startswith("/"):
        p = "/" + p
    p = re.sub(r"\{[^}]+\}", "{}", p)
    p = re.sub(r"\$\{[^}]+\}", "{}", p)
    p = re.sub(r"\$[A-Za-z_][A-Za-z0-9_]*", "{}", p)
    p = re.sub(r"/{2,}", "/", p)
    if len(p) > 1 and p.endswith("/"):
        p = p[:-1]
    return p


def _iter_files(base: Path, exts: tuple[str, ...]) -> list[Path]:
    result: list[Path] = []
    if not base.is_dir():
        return result
    for dp, dns, fns in os.walk(base):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS)
        for fn in sorted(fns):
            if fn.endswith(exts):
                result.append(Path(dp) / fn)
    return result


# ---------------------------------------------------------------------------
# Rust extractor
# ---------------------------------------------------------------------------

_RUST_ITEM_RE = re.compile(
    r"^\s*(?P<vis>pub(?:\([^)]*\))?\s+)?(?:async\s+)?(?:unsafe\s+)?"
    r"(?P<kind>fn|struct|enum|trait|const|type)\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
)


def extract_rust_symbols(
    ws: Workspace,
    crates_root: Path,
    repo_label: str,
    include_local: bool = True,
) -> list[SymbolRecord]:
    records: list[SymbolRecord] = []
    if not crates_root.is_dir():
        return records

    for crate_dir in sorted(p for p in crates_root.iterdir() if p.is_dir()):
        crate_name = crate_dir.name
        is_local = crate_name == "kwhale-connectors-local"
        if is_local and not include_local:
            continue
        layer = "local" if is_local else "public"
        for fpath in _iter_files(crate_dir, (".rs",)):
            rel_path = ws.rel(fpath)
            in_tests_dir = "/tests/" in rel_path
            try:
                lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            pending_test = False
            in_cfg_test = False
            for idx, line in enumerate(lines, 1):
                stripped = line.strip()
                if stripped.startswith("#[cfg(test)]"):
                    in_cfg_test = True
                if re.match(r"#\[(?:tokio::)?test\b", stripped):
                    pending_test = True
                    continue
                m = _RUST_ITEM_RE.match(line)
                if not m:
                    if stripped and not stripped.startswith("#[") and not stripped.startswith("//"):
                        pending_test = False
                    continue
                vis = (m.group("vis") or "").strip()
                kind = m.group("kind")
                name = m.group("name")
                is_test = pending_test or (in_tests_dir and kind == "fn" and name.startswith("test"))
                pending_test = False
                # Keep public items, tests, and route handler fns (often pub(crate) or private inside routes/)
                is_route_file = "/routes/" in rel_path
                if not (vis.startswith("pub") or is_test or (is_route_file and kind == "fn") or (in_cfg_test and is_test)):
                    continue
                sig = stripped[:160]
                records.append(
                    SymbolRecord(
                        repo=repo_label,
                        layer=layer,
                        lang="rust",
                        module=crate_name,
                        kind="test" if is_test else kind,
                        name=name,
                        signature=sig,
                        path=rel_path,
                        line=idx,
                        is_test=is_test,
                    )
                )
    return records


# ---------------------------------------------------------------------------
# Axum route extractor (`kwhale-api/src/lib.rs`)
# ---------------------------------------------------------------------------

_ROUTE_CALL_RE = re.compile(
    r'\.route\(\s*"([^"]+)"\s*,\s*((?:[a-z]+\([^)]+\)(?:\s*\.\s*[a-z]+\([^)]+\))*))',
    re.S,
)
_METHOD_HANDLER_RE = re.compile(r"\b(get|post|put|delete|patch|head|any)\(\s*([a-zA-Z0-9_:]+)\s*\)")


def extract_axum_routes(ws: Workspace) -> list[RouteRecord]:
    srs = ws.server_rs_dir()
    if not srs:
        return []
    lib_rs = srs / "crates" / "kwhale-api" / "src" / "lib.rs"
    if not lib_rs.is_file():
        return []
    text = lib_rs.read_text(encoding="utf-8", errors="replace")
    rel_lib = ws.rel(lib_rs)

    # Identify sub-router blocks inside build_router: v1, admin_api, embed_public, share_public, root
    group_prefixes = [
        ("let v1 = Router::new()", "/v1", "v1"),
        ("let admin_api = Router::new()", "/admin/api", "admin_api"),
        ("let embed_public = Router::new()", "/share/embed", "embed"),
        ("let share_public = Router::new()", "/share", "share"),
        ("let app = Router::new()", "", "root"),
        ("Router::new().route(\n", "", "root"),
    ]
    markers: list[tuple[int, str, str]] = []
    for needle, prefix, group in group_prefixes:
        pos = text.find(needle)
        if pos != -1:
            markers.append((pos, prefix, group))
    markers.sort()

    def _group_at(offset: int) -> tuple[str, str]:
        prefix, group = "", "root"
        for pos, pfx, grp in markers:
            if pos <= offset:
                prefix, group = pfx, grp
            else:
                break
        return prefix, group

    # Map handler `routes::mod::fn` -> actual file & line
    routes_dir = srs / "crates" / "kwhale-api" / "src" / "routes"
    handler_locs: dict[str, tuple[str, int]] = {}
    if routes_dir.is_dir():
        for rf in routes_dir.glob("*.rs"):
            mod = rf.stem
            rel_rf = ws.rel(rf)
            for idx, ln in enumerate(rf.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                m = re.match(r"^\s*pub(?:\([^)]*\))?\s+(?:async\s+)?fn\s+([A-Za-z_][A-Za-z0-9_]*)", ln)
                if m:
                    handler_locs[f"routes::{mod}::{m.group(1)}"] = (rel_rf, idx)

    results: list[RouteRecord] = []
    seen: set[tuple[str, str]] = set()
    for m in _ROUTE_CALL_RE.finditer(text):
        sub_path = m.group(1)
        methods_expr = m.group(2)
        prefix, group = _group_at(m.start())
        full_path = f"{prefix}{sub_path}" if prefix else sub_path
        if full_path != "/" and full_path.endswith("/") and group != "root" and sub_path == "/":
            pass  # keep `/share/`
        fallback_line = text[: m.start()].count("\n") + 1
        for hm in _METHOD_HANDLER_RE.finditer(methods_expr):
            method = hm.group(1).upper()
            handler = hm.group(2)
            key = (method, full_path)
            if key in seen:
                continue
            seen.add(key)
            rfile, rline = handler_locs.get(handler, (rel_lib, fallback_line))
            results.append(
                RouteRecord(
                    method=method,
                    path=full_path,
                    norm_path=normalize_route_path(full_path),
                    router_group=group,
                    rust_handler=handler,
                    rust_file=rfile,
                    rust_line=rline,
                )
            )
    return results


# ---------------------------------------------------------------------------
# OpenAPI extractor (`kwhale-android/api/openapi.yaml`)
# ---------------------------------------------------------------------------


def extract_openapi_routes(ws: Workspace) -> dict[tuple[str, str], tuple[str, int]]:
    """Return {(METHOD, norm_v1_path): (operationId, line)} from openapi.yaml."""
    android = ws.repo_path("android")
    if not android:
        return {}
    oa = android / "api" / "openapi.yaml"
    if not oa.is_file():
        return {}
    lines = oa.read_text(encoding="utf-8", errors="replace").splitlines()
    out: dict[tuple[str, str], tuple[str, int]] = {}
    cur_path: str | None = None
    cur_method: str | None = None
    cur_line = 0
    in_paths = False
    for idx, line in enumerate(lines, 1):
        if line.startswith("paths:"):
            in_paths = True
            continue
        if in_paths and re.match(r"^[a-zA-Z]", line):
            in_paths = False
            continue
        if not in_paths:
            continue
        mp = re.match(r"^  (/[^:\s]+):\s*$", line)
        if mp:
            cur_path = mp.group(1)
            cur_method = None
            continue
        mm = re.match(r"^    (get|post|put|delete|patch|head):\s*$", line)
        if mm and cur_path:
            cur_method = mm.group(1).upper()
            cur_line = idx
            norm = normalize_route_path("/v1" + cur_path if not cur_path.startswith("/v1") else cur_path)
            out[(cur_method, norm)] = ("", cur_line)
            continue
        mo = re.match(r"^      operationId:\s*(\S+)", line)
        if mo and cur_path and cur_method:
            norm = normalize_route_path("/v1" + cur_path if not cur_path.startswith("/v1") else cur_path)
            out[(cur_method, norm)] = (mo.group(1), cur_line)
    return out


# ---------------------------------------------------------------------------
# Kotlin / Android extractor + KwhaleApi.kt route mapping
# ---------------------------------------------------------------------------

_KT_ITEM_RE = re.compile(
    r"^\s*(?:(?:public|internal|private|open|abstract|sealed|data|enum|value|inline|suspend|override|operator)\s+)*"
    r"(?P<kind>class|interface|object|fun)\s+(?:<[^>]+>\s+)?(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
)


def extract_android_symbols(ws: Workspace) -> list[SymbolRecord]:
    android = ws.repo_path("android")
    if not android:
        return []
    modules = ["core/model", "core/network", "core/player", "core/design", "app"]
    records: list[SymbolRecord] = []
    for mod in modules:
        mod_dir = android / mod
        if not mod_dir.is_dir():
            continue
        gradle_mod = ":" + mod.replace("/", ":")
        for fpath in _iter_files(mod_dir, (".kt",)):
            rel_path = ws.rel(fpath)
            is_test_file = "/test/" in rel_path or "/androidTest/" in rel_path
            try:
                lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            pending_composable = False
            pending_test = False
            for idx, line in enumerate(lines, 1):
                stripped = line.strip()
                if stripped.startswith("@Composable"):
                    pending_composable = True
                    continue
                if stripped.startswith("@Test"):
                    pending_test = True
                    continue
                m = _KT_ITEM_RE.match(line)
                if not m:
                    if stripped and not stripped.startswith("@") and not stripped.startswith("//"):
                        pending_composable = False
                        pending_test = False
                    continue
                kind = m.group("kind")
                name = m.group("name")
                is_private = re.match(r"^\s*private\b", line) is not None
                is_test = pending_test or (is_test_file and kind == "fun" and "test" in name.lower())
                if pending_composable and kind == "fun":
                    kind = "composable"
                pending_composable = False
                pending_test = False
                if is_private and not is_test:
                    continue
                records.append(
                    SymbolRecord(
                        repo="android",
                        layer="public",
                        lang="kotlin",
                        module=gradle_mod,
                        kind="test" if is_test else kind,
                        name=name,
                        signature=stripped[:160],
                        path=rel_path,
                        line=idx,
                        is_test=is_test,
                    )
                )
    return records


def extract_android_api_routes(ws: Workspace) -> dict[tuple[str, str], tuple[str, int]]:
    """Map {(METHOD, norm_v1_path): (KwhaleApi.method, line)} from KwhaleApi.kt."""
    android = ws.repo_path("android")
    if not android:
        return {}
    api_kt = android / "core/network/src/main/kotlin/org/dueattendant149/kwhale/network/KwhaleApi.kt"
    if not api_kt.is_file():
        return {}
    lines = api_kt.read_text(encoding="utf-8", errors="replace").splitlines()
    out: dict[tuple[str, str], tuple[str, int]] = {}
    cur_fn = ""
    cur_fn_line = 0
    call_re = re.compile(
        r'client\.(get|post|put|patch|delete|head|postUnit|putUnit|deleteUnit|patchUnit|getRaw|postMultipart|putBytes|streamUrl|imageUrl)\s*\(\s*"([^"]+)"'
    )
    multi_call_re = re.compile(
        r"client\.(get|post|put|patch|delete|head|postUnit|putUnit|deleteUnit|patchUnit|getRaw|postMultipart|putBytes)\s*\(\s*$"
    )
    pending_verb: str | None = None
    for idx, line in enumerate(lines, 1):
        mf = re.match(r"^\s*(?:suspend\s+)?fun\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", line)
        if mf:
            cur_fn = mf.group(1)
            cur_fn_line = idx
            pending_verb = None
        if pending_verb:
            ms = re.search(r'"(/[^"]*)"', line)
            if ms and cur_fn:
                verb = re.sub(r"(Unit|Raw|Multipart|Bytes)$", "", pending_verb).upper()
                path = ms.group(1)
                norm = normalize_route_path("/v1" + path if not path.startswith("/v1") else path)
                out[(verb, norm)] = (f"KwhaleApi.{cur_fn}", cur_fn_line)
                pending_verb = None
                continue
            elif line.strip():
                pending_verb = None
        mc = call_re.search(line)
        if mc and cur_fn:
            raw_verb = mc.group(1)
            verb = "GET" if raw_verb in ("streamUrl", "imageUrl") else re.sub(r"(Unit|Raw|Multipart|Bytes)$", "", raw_verb).upper()
            path = mc.group(2)
            if path.startswith("/"):
                norm = normalize_route_path("/v1" + path if not path.startswith("/v1") else path)
                out[(verb, norm)] = (f"KwhaleApi.{cur_fn}", cur_fn_line)
        else:
            mm = multi_call_re.search(line)
            if mm:
                pending_verb = mm.group(1)
    return out


# ---------------------------------------------------------------------------
# SQL schema extractor (`kwhale-v3/server/app/schema.sql`)
# ---------------------------------------------------------------------------


def extract_sql_tables(ws: Workspace) -> list[SqlTableRecord]:
    srv = ws.repo_path("server")
    if not srv:
        return []
    schema_sql = srv / "server" / "app" / "schema.sql"
    if not schema_sql.is_file():
        return []
    rel_path = ws.rel(schema_sql)
    lines = schema_sql.read_text(encoding="utf-8", errors="replace").splitlines()
    records: list[SqlTableRecord] = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        mt = re.match(r"^\s*CREATE\s+TABLE(?:\s+IF\s+NOT\s+EXISTS)?\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(", ln, re.I)
        if mt:
            tname = mt.group(1)
            start_line = i + 1
            cols: list[str] = []
            i += 1
            while i < len(lines):
                cln = lines[i].strip()
                if cln.startswith(");"):
                    break
                if cln and not cln.startswith("--") and not re.match(r"^(PRIMARY|FOREIGN|UNIQUE|CHECK|CONSTRAINT)\b", cln, re.I):
                    mc = re.match(r"^([a-zA-Z_][a-zA-Z0-9_]*)\s+([A-Za-z0-9_()\[\]]+)", cln)
                    if mc:
                        cols.append(f"{mc.group(1)}:{mc.group(2)}")
                i += 1
            records.append(SqlTableRecord(name=tname, kind="table", columns=cols, path=rel_path, line=start_line))
        else:
            mv = re.match(
                r"^\s*CREATE\s+MATERIALIZED\s+VIEW(?:\s+IF\s+NOT\s+EXISTS)?\s+([a-zA-Z_][a-zA-Z0-9_]*)",
                ln,
                re.I,
            )
            if mv:
                records.append(
                    SqlTableRecord(name=mv.group(1), kind="materialized_view", columns=[], path=rel_path, line=i + 1)
                )
        i += 1
    return records


# ---------------------------------------------------------------------------
# Desktop (Rust + Slint) & Discord (Python) lightweight extractors
# ---------------------------------------------------------------------------


def extract_desktop_symbols(ws: Workspace) -> list[SymbolRecord]:
    desk = ws.repo_path("desktop")
    if not desk:
        return []
    records = extract_rust_symbols(ws, desk / "crates", "desktop", include_local=False)
    for fpath in _iter_files(desk / "crates", (".slint",)):
        rel = ws.rel(fpath)
        for idx, line in enumerate(fpath.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            m = re.match(r"^\s*export\s+(?:component|global|struct|enum)\s+([A-Za-z_][A-Za-z0-9_]*)", line)
            if m:
                records.append(
                    SymbolRecord(
                        repo="desktop",
                        layer="public",
                        lang="slint",
                        module="kwhale-ui",
                        kind="component",
                        name=m.group(1),
                        signature=line.strip()[:140],
                        path=rel,
                        line=idx,
                    )
                )
    return records


def extract_python_symbols(ws: Workspace, base: Path, repo_label: str, module_prefix: str) -> list[SymbolRecord]:
    records: list[SymbolRecord] = []
    if not base.is_dir():
        return records
    for fpath in _iter_files(base, (".py",)):
        rel = ws.rel(fpath)
        is_test_file = "/tests/" in rel or fpath.name.startswith("test_")
        mod = f"{module_prefix}.{fpath.stem}"
        for idx, line in enumerate(fpath.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            m = re.match(r"^(?:async\s+)?(def|class)\s+([A-Za-z_][A-Za-z0-9_]*)", line)
            if not m:
                continue
            kind, name = m.group(1), m.group(2)
            if name.startswith("_") and not name.startswith("__init__"):
                continue
            is_test = is_test_file and name.startswith("test_")
            records.append(
                SymbolRecord(
                    repo=repo_label,
                    layer="public",
                    lang="python",
                    module=mod,
                    kind="test" if is_test else ("fn" if kind == "def" else "class"),
                    name=name,
                    signature=line.strip()[:140],
                    path=rel,
                    line=idx,
                    is_test=is_test,
                )
            )
    return records


# ---------------------------------------------------------------------------
# Merged end-to-end routes
# ---------------------------------------------------------------------------


def extract_all_routes(ws: Workspace) -> list[RouteRecord]:
    rust_routes = extract_axum_routes(ws)
    oa_routes = extract_openapi_routes(ws)
    kt_routes = extract_android_api_routes(ws)

    merged: list[RouteRecord] = []
    seen_keys: set[tuple[str, str]] = set()
    for r in rust_routes:
        key = (r.method, r.norm_path)
        seen_keys.add(key)
        oa_op, oa_line = oa_routes.get(key, ("", 0))
        kt_fn, kt_line = kt_routes.get(key, ("", 0))
        merged.append(
            RouteRecord(
                method=r.method,
                path=r.path,
                norm_path=r.norm_path,
                router_group=r.router_group,
                rust_handler=r.rust_handler,
                rust_file=r.rust_file,
                rust_line=r.rust_line,
                openapi_op=oa_op,
                openapi_line=oa_line,
                android_method=kt_fn,
                android_line=kt_line,
            )
        )
    # Include any OpenAPI-only routes so drift checks can spot them
    for (method, norm_path), (oa_op, oa_line) in sorted(oa_routes.items()):
        if (method, norm_path) not in seen_keys:
            kt_fn, kt_line = kt_routes.get((method, norm_path), ("", 0))
            merged.append(
                RouteRecord(
                    method=method,
                    path=norm_path,
                    norm_path=norm_path,
                    router_group="openapi_only",
                    openapi_op=oa_op,
                    openapi_line=oa_line,
                    android_method=kt_fn,
                    android_line=kt_line,
                )
            )
    return merged


# ---------------------------------------------------------------------------
# Markdown knowledge extractor
# ---------------------------------------------------------------------------


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str, int]:
    """Parse leading YAML frontmatter. Returns (meta_dict, body_text, body_start_line)."""
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return {}, text, 1
    lines = text.splitlines()
    end_idx = None
    for idx in range(1, min(len(lines), 60)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, text, 1
    raw_yaml = "\n".join(lines[1:end_idx])
    try:
        meta = yaml.safe_load(raw_yaml) or {}
        if not isinstance(meta, dict):
            meta = {}
    except yaml.YAMLError:
        meta = {}
    body = "\n".join(lines[end_idx + 1 :])
    return meta, body, end_idx + 2


def extract_markdown_chunks(
    ws: Workspace,
    md_path: Path,
    default_layer: str,
    default_doc_type: str = "doc",
    default_scope: str = "code",
) -> list[DocChunk]:
    try:
        text = md_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    meta, body, body_start = parse_frontmatter(text)
    layer = str(meta.get("layer", default_layer))
    doc_type = str(meta.get("doc_type", default_doc_type))
    scope = str(meta.get("scope", default_scope))
    rel = ws.rel(md_path)

    chunks: list[DocChunk] = []
    cur_heading = md_path.stem
    cur_line = body_start
    buf: list[str] = []

    def flush() -> None:
        content = "\n".join(buf).strip()
        if content:
            chunks.append(
                DocChunk(
                    layer=layer,
                    doc_type=doc_type,
                    scope=scope,
                    path=rel,
                    heading=cur_heading,
                    body=content[:4000],
                    line=cur_line,
                    frontmatter=meta,
                )
            )

    for offset, line in enumerate(body.splitlines()):
        m = re.match(r"^(#{1,3})\s+(.+)$", line)
        if m:
            flush()
            cur_heading = m.group(2).strip()
            cur_line = body_start + offset
            buf = []
        else:
            buf.append(line)
    flush()
    return chunks


def collect_all_doc_chunks(ws: Workspace, include_legacy: bool = False) -> list[DocChunk]:
    """Collect chunks from Layer 1 knowledge, dev skills, Layer 2 overlay, and repo ADRs/AGENTS.

    Excludes `archive/` and User/Playlist skills (`domain: user`) from dev search by default.
    """
    chunks: list[DocChunk] = []

    # 1. Layer 1: agent/knowledge/**/*.md
    if ws.knowledge_dir.is_dir():
        for md in sorted(ws.knowledge_dir.rglob("*.md")):
            if "archive" in md.parts and not include_legacy:
                continue
            chunks.extend(extract_markdown_chunks(ws, md, default_layer="public", default_doc_type="knowledge"))

    # 2. Dev skills only (`domain != user`)
    if ws.skills_dir.is_dir():
        for md in sorted(ws.skills_dir.glob("*/SKILL.md")):
            text = md.read_text(encoding="utf-8", errors="replace")
            meta, _, _ = parse_frontmatter(text)
            if str(meta.get("domain", "")).lower() == "user" and not include_legacy:
                continue
            chunks.extend(extract_markdown_chunks(ws, md, default_layer="skill", default_doc_type="skill"))

    # 3. Layer 2: local overlay (excluding archive/ unless include_legacy)
    if ws.overlay_exists:
        for md in sorted(ws.overlay_dir.rglob("*.md")):
            rel_parts = md.relative_to(ws.overlay_dir).parts
            if not include_legacy and ("archive" in rel_parts or "specs" in rel_parts):
                continue
            chunks.extend(extract_markdown_chunks(ws, md, default_layer="local", default_doc_type="overlay"))

    # 4. Repo-local AGENTS.md and Rust server-rs/docs (ADRs, design system, shadow runbook)
    for role in ("server", "android", "desktop", "discord"):
        rpath = ws.repo_path(role)
        if not rpath:
            continue
        agents_md = rpath / "AGENTS.md"
        if agents_md.is_file():
            chunks.extend(extract_markdown_chunks(ws, agents_md, default_layer="repo", default_doc_type="router"))
    srs = ws.server_rs_dir()
    if srs and (srs / "docs").is_dir():
        for md in sorted((srs / "docs").rglob("*.md")):
            chunks.extend(extract_markdown_chunks(ws, md, default_layer="repo", default_doc_type="adr"))

    return chunks
