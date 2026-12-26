"""Agent documentation authoring interface, manifest routing, subsystem lookup, and verification gate.

Provides:
- `load_manifests(ws)` — merges Layer 1 (`agent/knowledge/docs-manifest.yaml`) and Layer 2 (`<overlay>/overlay-manifest.yaml`)
- `map_subsystem(ws, name)` — compact subsystem card + auto-listed code paths, tests, and doc files
- `docs_targets_for_changes(ws, paths)` — matches changed code paths / git diff to owning docs
- `docs_append_entry(ws, kind, title, body, ...)` — safe structured append for ADR / incident / symptom / decision / connector_note
- `docs_verify(ws, ...)` — validates frontmatter stamps, links, route parity, and public-layer leak guard
"""

from __future__ import annotations

import fnmatch
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from .extractors import extract_all_routes, parse_frontmatter
from .workspace import Workspace, git_changed_files

REQUIRED_FRONTMATTER_KEYS = ("verified_at", "owns", "breaks_if", "layer", "doc_type")

# Patterns forbidden inside Layer 1 (public `agent/` repo)
PUBLIC_LEAK_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private_lan_ip", re.compile(r"\b192\.168\.\d+\.\d+\b")),
    ("prague_edge_ip", re.compile(r"\b13\.143\.234\.248\b")),
    ("home_origin_ip", re.compile(r"\b83\.239\.97\.132\b")),
    ("hardcoded_linux_home", re.compile(r"/(?:var/)?home/[A-Za-z0-9_.-]+/")),
    ("hardcoded_macos_home", re.compile(r"/Users/[A-Za-z0-9_.-]+/")),
    ("secret_literal", re.compile(r"""(?:password|secret|api_key|token)\s*[:=]\s*['"][A-Za-z0-9_+/=-]{16,}['"]""", re.I)),
]


def _load_yaml_file(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except (OSError, yaml.YAMLError):
        return {}


def load_manifests(ws: Workspace) -> dict[str, Any]:
    """Load Layer 1 docs-manifest.yaml and optional Layer 2 overlay-manifest.yaml."""
    l1_path = ws.knowledge_dir / "docs-manifest.yaml"
    l1 = _load_yaml_file(l1_path)
    docs_entries: list[dict[str, Any]] = []
    subsystems: dict[str, dict[str, Any]] = {}

    for entry in l1.get("documents", []):
        if isinstance(entry, dict):
            e = dict(entry)
            e.setdefault("layer", "public")
            docs_entries.append(e)
    for k, v in (l1.get("subsystems") or {}).items():
        if isinstance(v, dict):
            subsystems[k] = dict(v)

    if ws.overlay_exists:
        l2_path = ws.overlay_dir / "overlay-manifest.yaml"
        l2 = _load_yaml_file(l2_path)
        for entry in l2.get("documents", []):
            if isinstance(entry, dict):
                e = dict(entry)
                e.setdefault("layer", "local")
                # Normalize overlay-relative path to workspace-relative
                raw_doc = str(e.get("doc", ""))
                if raw_doc and not raw_doc.startswith(("overlay/", "docs/", "agent/")):
                    e["doc"] = ws.rel(ws.overlay_dir / raw_doc)
                docs_entries.append(e)
        for k, v in (l2.get("subsystems") or {}).items():
            if isinstance(v, dict):
                subsystems[k] = dict(v)

    return {"documents": docs_entries, "subsystems": subsystems}


def _glob_matches(path: str, pattern: str) -> bool:
    p = path.strip().lstrip("./")
    pat = pattern.strip().lstrip("./")
    if pat.endswith("/**"):
        prefix = pat[:-3]
        return p == prefix or p.startswith(prefix + "/")
    if "**" in pat:
        regex = "^" + re.escape(pat).replace(r"\*\*", ".*").replace(r"\*", "[^/]*") + "$"
        return re.match(regex, p) is not None
    return fnmatch.fnmatch(p, pat)


def docs_targets_for_changes(
    ws: Workspace,
    paths: list[str] | None = None,
    use_git_diff: bool = True,
) -> dict[str, Any]:
    """Determine which documentation files and auto-maps need updates for given changed code paths."""
    changed = [p.strip().lstrip("./") for p in (paths or []) if p.strip()]
    if not changed and use_git_diff:
        changed = git_changed_files(ws)
    manifest = load_manifests(ws)
    targets: dict[str, dict[str, Any]] = {}
    unmapped: list[str] = []

    for cp in changed:
        matched_any = False
        for entry in manifest["documents"]:
            globs = entry.get("owns", [])
            if isinstance(globs, str):
                globs = [globs]
            if any(_glob_matches(cp, g) for g in globs):
                matched_any = True
                doc = str(entry["doc"])
                if doc not in targets:
                    targets[doc] = {
                        "doc": doc,
                        "layer": entry.get("layer", "public"),
                        "doc_type": entry.get("doc_type", "doc"),
                        "rebuild_maps": bool(entry.get("rebuild_maps", False)),
                        "guidance": entry.get("guidance", ""),
                        "matched_files": [],
                    }
                targets[doc]["matched_files"].append(cp)
        if not matched_any and not cp.endswith(".md"):
            unmapped.append(cp)

    return {
        "changed_count": len(changed),
        "targets": list(targets.values()),
        "needs_rebuild_maps": any(t["rebuild_maps"] for t in targets.values()),
        "unmapped_code_files": unmapped[:30],
    }


def map_subsystem(ws: Workspace, name: str) -> dict[str, Any]:
    """Return a compact, high-signal subsystem card (docs, code globs, key files, tests, invariants)."""
    manifest = load_manifests(ws)
    subs = manifest["subsystems"]
    q = name.strip().lower()
    if not q or q == "list":
        return {
            "available_subsystems": {
                k: {
                    "title": v.get("title", k),
                    "layer": v.get("layer", "public"),
                    "doc": v.get("doc", ""),
                }
                for k, v in sorted(subs.items())
            }
        }
    key = None
    if q in subs:
        key = q
    else:
        for k, v in subs.items():
            hay = f"{k} {v.get('title', '')} {' '.join(v.get('aliases', []))}".lower()
            if q in hay:
                key = k
                break
    if not key:
        return {
            "error": f"Unknown subsystem '{name}'. Choose one of: {', '.join(sorted(subs.keys()))}",
            "available_subsystems": sorted(subs.keys()),
        }

    spec = dict(subs[key])
    doc_path = str(spec.get("doc", ""))
    doc_excerpt = ""
    if doc_path:
        abs_doc = ws.resolve_rel(doc_path)
        if abs_doc.is_file():
            doc_excerpt = abs_doc.read_text(encoding="utf-8", errors="replace")[:6000]
    return {
        "subsystem": key,
        "title": spec.get("title", key),
        "layer": spec.get("layer", "public"),
        "doc": doc_path,
        "code_paths": spec.get("code_paths", []),
        "test_command": spec.get("test_command", ""),
        "invariants": spec.get("invariants", []),
        "doc_content": doc_excerpt,
    }


def docs_append_entry(
    ws: Workspace,
    kind: str,
    title: str,
    body: str,
    target_layer: str | None = None,
    symptom_area: str | None = None,
    files: list[str] | None = None,
) -> dict[str, Any]:
    """Safely append a structured entry to the right Layer 1 or Layer 2 document.

    Supported `kind`:
    - `symptom` -> Layer 1 `agent/knowledge/symptoms.md` (symptom -> file/symbol/test table/entry)
    - `adr` -> Layer 2 `<overlay>/decisions/DECISIONS_AND_INCIDENTS.md` (or Layer 1 if `target_layer='public'`)
    - `decision` -> Layer 2 `<overlay>/decisions/DECISIONS_AND_INCIDENTS.md`
    - `incident` -> Layer 2 `<overlay>/decisions/DECISIONS_AND_INCIDENTS.md`
    - `connector_note` -> Layer 2 `<overlay>/connectors-local/CONNECTORS_LOCAL.md`
    """
    k = kind.strip().lower()
    if k not in {"symptom", "adr", "decision", "incident", "connector_note"}:
        return {
            "ok": False,
            "error": f"Unsupported kind '{kind}'. Use one of: symptom, adr, decision, incident, connector_note.",
        }

    layer = (target_layer or ("public" if k == "symptom" else "local")).lower()
    # Guard against leaking private data into Layer 1
    if layer == "public":
        combined = f"{title}\n{body}\n{' '.join(files or [])}"
        for leak_name, rx in PUBLIC_LEAK_PATTERNS:
            if rx.search(combined):
                return {
                    "ok": False,
                    "error": f"Refused to write private data ({leak_name}) into public Layer 1. Use target_layer='local'.",
                }

    if layer == "local" and not ws.overlay_exists:
        return {
            "ok": False,
            "error": "Layer 2 overlay does not exist yet. Run `kwhale-dev init-overlay` first.",
        }

    if k == "symptom":
        dest = ws.knowledge_dir / "symptoms.md"
    elif k == "connector_note":
        dest = ws.overlay_dir / "connectors-local" / "CONNECTORS_LOCAL.md"
    else:
        dest = ws.overlay_dir / "decisions" / "DECISIONS_AND_INCIDENTS.md"

    if not dest.is_file():
        return {
            "ok": False,
            "error": f"Target document does not exist: {ws.rel(dest)}. Initialize docs or overlay first.",
        }

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    commits = []
    for role in ("server", "android", "agent"):
        r = ws.repos.get(role)
        if r and r.exists and r.commit:
            commits.append(f"{role}:{r.commit}")
    stamp = ", ".join(commits) if commits else "local"

    file_list = ", ".join(f"`{f}`" for f in (files or []))
    if k == "symptom":
        area = symptom_area or "General"
        entry = f"\n### [{today}] {area} — {title}\n\n"
        if file_list:
            entry += f"- **Files:** {file_list}\n"
        entry += f"- **Details:** {body.strip()}\n"
    else:
        tag = {"adr": "ADR", "decision": "DEC", "incident": "INC", "connector_note": "CONN"}[k]
        entry = f"\n### [{tag} · {today}] {title}\n\n"
        entry += f"- **Recorded at:** `{stamp}`\n"
        if file_list:
            entry += f"- **Files:** {file_list}\n"
        entry += f"\n{body.strip()}\n"

    orig = dest.read_text(encoding="utf-8")
    # Update verified_at date in frontmatter if present
    updated_head = re.sub(
        r"^(verified_at:\s*)\d{4}-\d{2}-\d{2}",
        rf"\g<1>{today}",
        orig,
        count=1,
        flags=re.M,
    )
    dest.write_text(updated_head.rstrip() + "\n" + entry, encoding="utf-8")
    return {"ok": True, "path": ws.rel(dest), "layer": layer, "kind": k}


def _check_markdown_links(ws: Workspace, md_path: Path, body: str) -> list[str]:
    errors: list[str] = []
    # Strip fenced code blocks before checking markdown links
    clean = re.sub(r"```.*?```", "", body, flags=re.S)
    for m in re.finditer(r"\[[^\]]+\]\(([^)#]+)(?:#[^)]*)?\)", clean):
        href = m.group(1).strip()
        if not href or href.startswith(("http://", "https://", "mailto:", "file://", "#")):
            continue
        resolved = (md_path.parent / href).resolve()
        if not resolved.exists():
            errors.append(f"Broken relative link `{href}` in `{ws.rel(md_path)}`")
    return errors


def _scan_public_leaks(ws: Workspace) -> list[str]:
    """Scan Layer 1 (`agent/knowledge/`, `agent/skills/`, `agent/templates/`, `agent/README*.md`) for leaks."""
    leaks: list[str] = []
    targets: list[Path] = []
    for sub in ("knowledge", "skills", "templates"):
        d = ws.agent_dir / sub
        if d.is_dir():
            targets.extend(sorted(d.rglob("*")))
    for fname in ("README.md", "README.ru.md", "AGENTS.md"):
        p = ws.agent_dir / fname
        if p.is_file():
            targets.append(p)

    for fp in targets:
        if not fp.is_file() or fp.suffix not in {".md", ".yaml", ".yml", ".toml", ".json"}:
            continue
        try:
            text = fp.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for leak_name, rx in PUBLIC_LEAK_PATTERNS:
            m = rx.search(text)
            if m:
                leaks.append(f"Public leak ({leak_name}) in `{ws.rel(fp)}`: matched `{m.group(0)[:40]}`")
    return leaks


def docs_verify(ws: Workspace, changed_only: bool = False) -> dict[str, Any]:
    """Run full verification gate on Layer 1 + Layer 2 docs, links, stamps, leaks, and route parity."""
    manifest = load_manifests(ws)
    errors: list[str] = []
    warnings: list[str] = []
    checked_docs = 0

    changed_set: set[str] | None = None
    if changed_only:
        changed_set = set(git_changed_files(ws))

    for entry in manifest["documents"]:
        doc_rel = str(entry.get("doc", ""))
        if not doc_rel:
            continue
        if changed_set is not None and doc_rel not in changed_set:
            continue
        abs_path = ws.resolve_rel(doc_rel)
        if not abs_path.is_file():
            errors.append(f"Manifest doc missing on disk: `{doc_rel}`")
            continue
        checked_docs += 1
        text = abs_path.read_text(encoding="utf-8", errors="replace")
        meta, body, _ = parse_frontmatter(text)
        missing = [k for k in REQUIRED_FRONTMATTER_KEYS if not meta.get(k)]
        if missing:
            errors.append(f"Missing frontmatter keys {missing} in `{doc_rel}`")
        errors.extend(_check_markdown_links(ws, abs_path, body))

    # Public leak check (always runs!)
    errors.extend(_scan_public_leaks(ws))

    # Route parity check (informational / warning if OpenAPI has routes missing in Rust)
    routes = extract_all_routes(ws)
    openapi_only = [f"{r.method} {r.path}" for r in routes if r.router_group == "openapi_only"]
    if openapi_only:
        warnings.append(f"OpenAPI routes not matched in Rust Axum router ({len(openapi_only)}): {openapi_only[:8]}")

    # Check every public Rust crate is covered by manifest owns
    srs = ws.server_rs_dir()
    if srs and (srs / "crates").is_dir():
        all_owns: list[str] = []
        for e in manifest["documents"]:
            ow = e.get("owns", [])
            all_owns.extend([ow] if isinstance(ow, str) else ow)
        for cdir in sorted(p for p in (srs / "crates").iterdir() if p.is_dir()):
            if cdir.name == "kwhale-connectors-local" and not ws.overlay_exists:
                continue
            sample = f"{ws.rel(cdir)}/src/lib.rs"
            if not any(_glob_matches(sample, g) for g in all_owns):
                warnings.append(f"Crate `{cdir.name}` has no owning doc glob in manifest")

    return {
        "ok": len(errors) == 0,
        "checked_docs": checked_docs,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "routes_indexed": len(routes),
    }
