---
verified_at: 2026-12-26 · server 85e7477 · android c8559be · desktop 31f0328 · discord dac09ae · agent 212862f
owns: kwhale-desktop/crates/**, kwhale-discord/kwhale_discord/**
breaks_if: меняется состав крейтов desktop или модулей discord-бота
layer: public
doc_type: map
---

# Auto-Generated Map: Desktop & Discord Overview

> Generated deterministically by `kwhale-dev rebuild-maps`. Do not edit inside `auto` markers.

<!-- auto:start:desktop_discord -->
### `kwhale-desktop` (Linux Rust + Slint / Adwaita / Qt)

| Crate | Files | LOC | Notable files |
|---|---:|---:|---|
| `kwhale-adw` | 5 | 7302 | `src/dialogs.rs`, `src/main.rs`, `src/shell.rs`, `src/style.rs`, `src/views.rs` |
| `kwhale-audio` | 4 | 1599 | `src/cache_proxy.rs`, `src/engine.rs`, `src/lib.rs`, `src/mpris.rs` |
| `kwhale-core` | 13 | 6326 | `src/app.rs`, `src/deep_link.rs`, `src/downloads.rs`, `src/error.rs`, `src/events.rs` |
| `kwhale-launcher` | 1 | 233 | `src/main.rs` |
| `kwhale-qt` | 2 | 3326 | `build.rs`, `src/main.rs` |
| `kwhale-ui` | 13 | 11401 | `build.rs`, `ui/icons.slint`, `ui/main.slint`, `ui/models.slint`, `ui/player_widget.slint` |

### `kwhale-discord` (Discord Bot + Lavalink/Voice)

| Module | LOC |
|---|---:|
| `kwhale_discord/__init__.py` | 3 |
| `kwhale_discord/__main__.py` | 42 |
| `kwhale_discord/auth_store.py` | 55 |
| `kwhale_discord/bot.py` | 171 |
| `kwhale_discord/commands/__init__.py` | 7 |
| `kwhale_discord/commands/auth.py` | 77 |
| `kwhale_discord/commands/playback.py` | 514 |
| `kwhale_discord/commands/playlists.py` | 127 |
| `kwhale_discord/config.py` | 68 |
| `kwhale_discord/dave_patch.py` | 77 |
| `kwhale_discord/kwhale.py` | 372 |
| `kwhale_discord/panel.py` | 512 |
| `kwhale_discord/player.py` | 550 |
| `kwhale_discord/player_core.py` | 158 |
| `kwhale_discord/stream.py` | 63 |
<!-- auto:end:desktop_discord -->
