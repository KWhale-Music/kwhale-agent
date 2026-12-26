# KWhale Agent (`kwhale-agent`)

[Русская версия](README.ru.md)

The agent repository for **KWhale** is cleanly split into **two independent contours** so music/playlist operations and codebase/development work never mix in code, MCP tools, or LLM context:

| Contour | Purpose | Entrypoints | Skills (`domain`) |
|---|---|---|---|
| **A. User / Playlists** | Operate a user's KWhale account over `/v1`: login, playlist import (Yandex, SoundCloud, YTM, VK, text, yt-dlp), search, library, mixes, shares | `kwhale-agent-mcp` (32 MCP tools) | `kwhale-ops`, `kwhale-api` (`user`) |
| **B. Dev / Codebase (Layer 1)** | Portable knowledge base for local & cloud coding models (128k-ready): Rust backend (`server-rs`), Android `0.1.32+`, SQLite FTS5 code/docs indexer, deterministic repo maps, endpoint tracer, docs authoring interface, and **Layer 2 overlay scaffolder** | `kwhale-dev` (CLI), `kwhale-dev-mcp` (11 MCP tools) | `kwhale-codebase`, `kwhale-bugfix-pipeline`, `kwhale-connectors`, `kwhale-proxy`, `kwhale-docs-author` (`dev`) |

---

## Install (portable, local git only)

```bash
cd agent
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
# Optional fallback parser for extra playlist hosts:
.venv/bin/pip install -e ".[fallback]"
```

No external services, network indexers, or hardcoded paths are required. Everything in Contour B works offline on pure local git + Python stdlib SQLite FTS5.

---

## Contour B — Dev / Codebase Layer (`kwhale-dev` & `kwhale-dev-mcp`)

### Two-Layer Documentation Model
1. **Layer 1 (Portable, tracked here in `agent/knowledge/` + `agent/skills/`):**
   - Full architecture & subsystem cards for **Rust backend (`kwhale-v3/server-rs/` + `dsp/`)** and **Android `0.1.32+` (`kwhale-android/`)**, plus overviews for `kwhale-desktop` and `kwhale-discord`.
   - Deterministic auto-generated maps (`agent/knowledge/maps/`): crates, 150+ HTTP routes (`Axum ↔ OpenAPI ↔ Android`), 55 SQL tables, Android modules/tests, desktop/discord.
   - Strict public-leak guard: zero private IPs, secrets, hardcoded home paths, or private connector internals.
2. **Layer 2 (Local Instance Overlay — private, outside public git):**
   - Documents private `kwhale-connectors-local` adapters, real deployment/Edge/GPU/ops topology, and local decisions/incidents.
   - **Bootstrap Layer 2 in any KWhale workspace:**
     ```bash
     kwhale-dev init-overlay               # creates Layer 2 (default: ../docs or $KWHALE_OVERLAY_DIR)
     kwhale-dev overlay-status             # shows TODO placeholders & undocumented local connectors
     kwhale-dev rebuild-maps               # refreshes auto blocks & rebuilds local SQLite FTS5 index
     kwhale-dev verify                     # checks frontmatter, links, route parity, public-leak guard
     ```

### Dev CLI & MCP Parity (11 Tools)

| Command (`kwhale-dev ...`) | MCP Tool (`kwhale-dev-mcp`) | Purpose |
|---|---|---|
| `overview` | `workspace_overview` | Workspace repos, git branches/commits, Layer 1 & Layer 2 status |
| `search "<q>"` | `search_knowledge` | FTS5 search over Layer 1, dev skills, Layer 2, and repo ADRs |
| `symbol <Name>` | `find_symbol` | Locate Rust/Kotlin/Python/Slint symbols + exact `path:line` |
| `trace <path>` | `trace_endpoint` | End-to-end trace: OpenAPI ↔ Rust Axum ↔ SQL tables ↔ Android `KwhaleApi` |
| `subsystem <name>` | `map_subsystem` | Compact subsystem card, code paths, invariants, and test command |
| `targets` | `docs_targets_for_changes` | Map current `git diff` / paths to owning docs via manifests |
| `append --kind ...` | `docs_append_entry` | Safely append `symptom`, `adr`, `decision`, `incident`, or `connector_note` |
| `rebuild-maps` | `docs_rebuild_maps` | Regenerate all `<!-- auto:... -->` maps & FTS5 index |
| `verify` | `docs_verify` | Validate stamps, links, route parity, and public-leak guard |
| `init-overlay` | `init_local_overlay` | Scaffold/refresh Layer 2 in any KWhale instance |
| `overlay-status` | `overlay_status` | Inspect Layer 2 completeness & local connector coverage |

### Portable MCP Config Snippets (Local Models / OpenCode)

Run from your KWhale workspace root (or set `KWHALE_WORKSPACE_ROOT` / `KWHALE_OVERLAY_DIR` in env).

**OpenCode (`opencode.json`):**
```json
{
  "mcp": {
    "kwhale-dev": {
      "type": "local",
      "command": ["agent/.venv/bin/kwhale-dev-mcp"],
      "environment": {
        "KWHALE_WORKSPACE_ROOT": "."
      },
      "enabled": true
    }
  }
}
```

**Generic MCP (`mcpServers` JSON):**
```json
{
  "mcpServers": {
    "kwhale-dev": {
      "command": "./agent/.venv/bin/kwhale-dev-mcp",
      "env": {
        "KWHALE_WORKSPACE_ROOT": "."
      }
    }
  }
}
```

---

## Contour A — User / Playlists MCP (`kwhale-agent-mcp`)

For interacting with a running KWhale server (playlists, search, likes, uploads, mixes, shares):

```json
{
  "mcpServers": {
    "kwhale-agent": {
      "command": "./agent/.venv/bin/kwhale-agent-mcp",
      "env": {
        "KWHALE_BASE_URL": "https://your-kwhale-instance.example"
      }
    }
  }
}
```

Never hardcode credentials or private domains in committed configs — pass `KWHALE_BASE_URL` via env or interactively via `login(email, password, base_url)`.

## Tests

```bash
cd agent
.venv/bin/pytest -q
.venv/bin/kwhale-dev verify
```

## License

MIT / see [`LICENSE`](LICENSE).
