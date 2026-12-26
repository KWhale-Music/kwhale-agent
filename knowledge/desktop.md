---
verified_at: 2026-12-26 (desktop 31f0328)
owns: kwhale-desktop/**
breaks_if: меняется состав крейтов kwhale-desktop, аудио-прокси или поддерживаемые UI-бэкенды
layer: public
doc_type: spec
---

# KWhale Linux Desktop Client (`kwhale-desktop`) — Обзор

Нативный Linux-клиент на Rust с тремя UI-оболочками (**Slint**, **GTK4/Libadwaita**, **Qt**) и единым бизнес-ядром.  
Автогенерируемая таблица крейтов и LOC: [`maps/desktop-discord.md`](maps/desktop-discord.md).

## 1. Структура крейтов (`kwhale-desktop/crates/`)

| Крейт | Назначение |
|---|---|
| `kwhale-core` | Общее ядро клиента: `KwhaleApi` (`network.rs`, `/v1` single-origin), `KwhaleCore` (`app.rs`), `downloads.rs`, `events.rs`, `reactions.rs`, `playback_state.rs`, `deep_link.rs`, `server_url.rs`, `storage.rs`, `theme.rs` |
| `kwhale-audio` | Аудио-движок (`engine.rs`), локальный HTTP-кеш-прокси (`cache_proxy.rs`), интеграция MPRIS2 (`mpris.rs`) |
| `kwhale-ui` | Основной интерфейс на **Slint** (`ui/*.slint`, `handlers.rs`, `state.rs`, `images.rs`, `tray.rs`, `platform.rs`) |
| `kwhale-adw` | Оболочка GTK4 / Libadwaita (`shell.rs`, `views.rs`, `dialogs.rs`, `style.rs`) |
| `kwhale-qt` | Оболочка Qt |
| `kwhale-launcher` | Лаунчер выбора активного UI-бэкенда |

## 2. Ключевые файлы и проверка

- Известные нестыковки с бэкендом фиксируются в `kwhale-desktop/docs/BACKEND_ISSUES.md`.
- Упаковка Linux-релизов: `kwhale-desktop/packaging/` (Flatpak; сборка в CI).
- Сборка и тесты:
  ```bash
  cd kwhale-desktop
  CARGO_BUILD_JOBS=4 cargo test --workspace
  ```
