"""Local SQLite FTS5 + symbol + route + SQL index for KWhale codebase & docs.

- Zero external services; pure Python stdlib `sqlite3` with FTS5.
- Stores ONLY portable workspace-relative paths.
- Excludes `archive/` and legacy Python `kwhale-v3/server/` (except `schema.sql`) by default.
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .extractors import (
    collect_all_doc_chunks,
    extract_all_routes,
    extract_android_symbols,
    extract_desktop_symbols,
    extract_python_symbols,
    extract_rust_symbols,
    extract_sql_tables,
    normalize_route_path,
)
from .workspace import Workspace

SCHEMA_DDL = """
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;

CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS symbols (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    repo TEXT NOT NULL,
    layer TEXT NOT NULL,
    lang TEXT NOT NULL,
    module TEXT NOT NULL,
    kind TEXT NOT NULL,
    name TEXT NOT NULL,
    signature TEXT NOT NULL,
    path TEXT NOT NULL,
    line INTEGER NOT NULL,
    is_test INTEGER NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS symbols_fts USING fts5(
    name,
    module,
    signature,
    path,
    content='symbols',
    content_rowid='id',
    tokenize="unicode61 tokenchars '_'"
);

CREATE TABLE IF NOT EXISTS routes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    method TEXT NOT NULL,
    path TEXT NOT NULL,
    norm_path TEXT NOT NULL,
    router_group TEXT NOT NULL,
    rust_handler TEXT NOT NULL,
    rust_file TEXT NOT NULL,
    rust_line INTEGER NOT NULL,
    openapi_op TEXT NOT NULL,
    openapi_line INTEGER NOT NULL,
    android_method TEXT NOT NULL,
    android_line INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS tables_sql (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,
    columns_json TEXT NOT NULL,
    path TEXT NOT NULL,
    line INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS docs_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    layer TEXT NOT NULL,
    doc_type TEXT NOT NULL,
    scope TEXT NOT NULL,
    path TEXT NOT NULL,
    heading TEXT NOT NULL,
    body TEXT NOT NULL,
    line INTEGER NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS docs_fts USING fts5(
    heading,
    body,
    path,
    content='docs_chunks',
    content_rowid='id',
    tokenize="unicode61 tokenchars '_-'"
);
"""


def _connect(index_path: Path) -> sqlite3.Connection:
    index_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(index_path))
    conn.row_factory = sqlite3.Row
    return conn


def _fts_query(raw: str, operator: str = "AND") -> str:
    tokens = re.findall(r"[A-Za-zА-Яа-яЁё0-9_./:-]+", raw.strip())
    if not tokens:
        return '""'
    parts: list[str] = []
    for tok in tokens[:10]:
        clean = tok.replace('"', "")
        if len(clean) >= 3 and re.match(r"^[A-Za-zА-Яа-яЁё0-9_]+$", clean):
            parts.append(f'"{clean}"*')
        else:
            parts.append(f'"{clean}"')
    op = " OR " if (operator == "OR" or len(parts) > 3) else " AND "
    return op.join(parts)


def build_index(ws: Workspace, include_legacy: bool = False) -> dict[str, Any]:
    """Rebuild the local SQLite FTS5 index from scratch."""
    if ws.index_path.exists():
        ws.index_path.unlink()
    conn = _connect(ws.index_path)
    try:
        conn.executescript(SCHEMA_DDL)

        # 1. Symbols
        symbols = []
        srs = ws.server_rs_dir()
        if srs:
            symbols.extend(extract_rust_symbols(ws, srs / "crates", "server-rs", include_local=True))
            dsp_dir = srs / "dsp"
            if dsp_dir.is_dir():
                symbols.extend(extract_python_symbols(ws, dsp_dir, "server-rs", "dsp"))
        symbols.extend(extract_android_symbols(ws))
        symbols.extend(extract_desktop_symbols(ws))
        disc = ws.repo_path("discord")
        if disc:
            symbols.extend(extract_python_symbols(ws, disc / "kwhale_discord", "discord", "kwhale_discord"))
        # Dev tools themselves (not user/playlist parsers)
        dev_pkg = ws.agent_dir / "kwhale_agent" / "dev"
        if dev_pkg.is_dir():
            symbols.extend(extract_python_symbols(ws, dev_pkg, "agent-dev", "kwhale_agent.dev"))

        conn.executemany(
            """
            INSERT INTO symbols (repo, layer, lang, module, kind, name, signature, path, line, is_test)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (s.repo, s.layer, s.lang, s.module, s.kind, s.name, s.signature, s.path, s.line, int(s.is_test))
                for s in symbols
            ],
        )
        conn.execute("INSERT INTO symbols_fts(symbols_fts) VALUES('rebuild')")

        # 2. Routes
        routes = extract_all_routes(ws)
        conn.executemany(
            """
            INSERT INTO routes (
                method, path, norm_path, router_group,
                rust_handler, rust_file, rust_line,
                openapi_op, openapi_line, android_method, android_line
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    r.method,
                    r.path,
                    r.norm_path,
                    r.router_group,
                    r.rust_handler,
                    r.rust_file,
                    r.rust_line,
                    r.openapi_op,
                    r.openapi_line,
                    r.android_method,
                    r.android_line,
                )
                for r in routes
            ],
        )

        # 3. SQL tables
        tables = extract_sql_tables(ws)
        conn.executemany(
            "INSERT INTO tables_sql (name, kind, columns_json, path, line) VALUES (?, ?, ?, ?, ?)",
            [(t.name, t.kind, json.dumps(t.columns), t.path, t.line) for t in tables],
        )

        # 4. Docs chunks
        chunks = collect_all_doc_chunks(ws, include_legacy=include_legacy)
        conn.executemany(
            """
            INSERT INTO docs_chunks (layer, doc_type, scope, path, heading, body, line)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [(c.layer, c.doc_type, c.scope, c.path, c.heading, c.body, c.line) for c in chunks],
        )
        conn.execute("INSERT INTO docs_fts(docs_fts) VALUES('rebuild')")

        stats = {
            "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "symbols": len(symbols),
            "routes": len(routes),
            "sql_tables": len(tables),
            "doc_chunks": len(chunks),
            "include_legacy": include_legacy,
        }
        conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('stats', ?)", (json.dumps(stats),))
        conn.commit()
        return stats
    finally:
        conn.close()


def ensure_index(ws: Workspace) -> None:
    if not ws.index_path.is_file():
        build_index(ws)


def search_knowledge(
    ws: Workspace,
    query: str,
    layer: str | None = None,
    include_infra_ops: bool = False,
    limit: int = 8,
) -> list[dict[str, Any]]:
    """FTS5 search across Layer 1 knowledge, dev skills, Layer 2 overlay, and repo ADRs."""
    ensure_index(ws)
    conn = _connect(ws.index_path)
    try:
        fts_q = _fts_query(query)
        sql = """
            SELECT d.layer, d.doc_type, d.scope, d.path, d.heading, d.line,
                   snippet(docs_fts, 1, '[', ']', '...', 36) AS excerpt,
                   bm25(docs_fts, 4.0, 1.0, 2.0) AS rank
            FROM docs_fts
            JOIN docs_chunks d ON docs_fts.rowid = d.id
            WHERE docs_fts MATCH ?
        """
        params: list[Any] = [fts_q]
        if layer:
            sql += " AND d.layer = ?"
            params.append(layer)
        if not include_infra_ops and not any(k in query.lower() for k in ("edge", "caddy", "nginx", "onboarding", "dns", "cloudflare")):
            sql += " AND d.scope != 'infra-ops'"
        sql += " ORDER BY rank LIMIT ?"
        params.append(limit)
        try:
            rows = conn.execute(sql, params).fetchall()
            if not rows:
                or_q = _fts_query(query, operator="OR")
                if or_q != fts_q:
                    params[0] = or_q
                    rows = conn.execute(sql, params).fetchall()
        except sqlite3.OperationalError:
            # Fallback to LIKE if FTS syntax is unusual
            like = f"%{query.strip()}%"
            rows = conn.execute(
                """
                SELECT layer, doc_type, scope, path, heading, line,
                       substr(body, 1, 260) AS excerpt, 0.0 AS rank
                FROM docs_chunks
                WHERE heading LIKE ? OR body LIKE ? OR path LIKE ?
                LIMIT ?
                """,
                (like, like, like, limit),
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def find_symbol(
    ws: Workspace,
    query: str,
    repo: str | None = None,
    kind: str | None = None,
    tests_only: bool = False,
    limit: int = 15,
) -> list[dict[str, Any]]:
    """Locate Rust/Kotlin/Python/Slint symbols by exact name, prefix, or FTS."""
    ensure_index(ws)
    conn = _connect(ws.index_path)
    try:
        q = query.strip()
        base_where: list[str] = []
        base_params: list[Any] = []
        if repo:
            base_where.append("s.repo = ?")
            base_params.append(repo)
        if kind:
            base_where.append("s.kind = ?")
            base_params.append(kind)
        if tests_only:
            base_where.append("s.is_test = 1")
        where_extra = (" AND " + " AND ".join(base_where)) if base_where else ""

        # 1. Exact or substring match on symbol name (highest precision)
        rows = conn.execute(
            f"""
            SELECT s.repo, s.layer, s.lang, s.module, s.kind, s.name, s.signature, s.path, s.line, s.is_test
            FROM symbols s
            WHERE (lower(s.name) = lower(?) OR lower(s.name) LIKE lower(?)) {where_extra}
            ORDER BY CASE WHEN lower(s.name) = lower(?) THEN 0 ELSE 1 END, s.is_test ASC, s.path ASC
            LIMIT ?
            """,
            [q, f"%{q}%", *base_params, q, limit],
        ).fetchall()
        if rows:
            return [dict(r) for r in rows]

        # 2. FTS fallback across name/module/signature/path
        fts_q = _fts_query(q)
        try:
            rows = conn.execute(
                f"""
                SELECT s.repo, s.layer, s.lang, s.module, s.kind, s.name, s.signature, s.path, s.line, s.is_test
                FROM symbols_fts
                JOIN symbols s ON symbols_fts.rowid = s.id
                WHERE symbols_fts MATCH ? {where_extra}
                ORDER BY bm25(symbols_fts, 5.0, 2.0, 1.5, 1.0)
                LIMIT ?
                """,
                [fts_q, *base_params, limit],
            ).fetchall()
        except sqlite3.OperationalError:
            rows = []
        return [dict(r) for r in rows]
    finally:
        conn.close()


def _extract_tables_touched(ws: Workspace, rust_file: str, handler_fn: str, known_tables: set[str]) -> list[str]:
    """Scan the Rust handler function body for referenced SQL tables."""
    if not rust_file or not handler_fn:
        return []
    fpath = ws.resolve_rel(rust_file)
    if not fpath.is_file():
        return []
    fn_short = handler_fn.split("::")[-1]
    lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
    start = None
    for idx, ln in enumerate(lines):
        if re.search(rf"\bfn\s+{re.escape(fn_short)}\b", ln):
            start = idx
            break
    if start is None:
        return []
    snippet = "\n".join(lines[start : start + 140])
    touched = sorted(
        t
        for t in known_tables
        if re.search(rf"\b(?:FROM|JOIN|INTO|UPDATE|TABLE)\s+{re.escape(t)}\b", snippet, re.I)
    )
    return touched


def trace_endpoint(ws: Workspace, query: str, limit: int = 10) -> list[dict[str, Any]]:
    """End-to-end trace: HTTP path/keyword -> OpenAPI -> Rust Axum handler -> SQL tables -> Android KwhaleApi."""
    ensure_index(ws)
    conn = _connect(ws.index_path)
    try:
        q = query.strip()
        norm_q = normalize_route_path(q) if q.startswith("/") else ""
        sql_tables = {r["name"] for r in conn.execute("SELECT name FROM tables_sql").fetchall()}

        rows = conn.execute(
            """
            SELECT method, path, norm_path, router_group,
                   rust_handler, rust_file, rust_line,
                   openapi_op, openapi_line, android_method, android_line
            FROM routes
            WHERE lower(path) LIKE lower(?)
               OR lower(norm_path) LIKE lower(?)
               OR lower(rust_handler) LIKE lower(?)
               OR lower(android_method) LIKE lower(?)
               OR lower(openapi_op) LIKE lower(?)
            ORDER BY CASE WHEN norm_path = ? THEN 0 WHEN path LIKE ? THEN 1 ELSE 2 END, path ASC
            LIMIT ?
            """,
            (
                f"%{q}%",
                f"%{norm_q or q}%",
                f"%{q}%",
                f"%{q}%",
                f"%{q}%",
                norm_q,
                f"%{q}%",
                limit,
            ),
        ).fetchall()

        out: list[dict[str, Any]] = []
        for r in rows:
            item = dict(r)
            item["sql_tables_touched"] = _extract_tables_touched(ws, r["rust_file"], r["rust_handler"], sql_tables)
            # Find Android callers of KwhaleApi.<method> if mapped
            if r["android_method"]:
                short = r["android_method"].split(".")[-1]
                item["android_api_file"] = "kwhale-android/core/network/src/main/kotlin/org/dueattendant149/kwhale/network/KwhaleApi.kt"
                item["android_method_short"] = short
            out.append(item)
        return out
    finally:
        conn.close()
