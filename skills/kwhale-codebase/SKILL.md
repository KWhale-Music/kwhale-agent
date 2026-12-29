---
name: kwhale-codebase
domain: dev
description: Карта кодовой базы KWhale для LLM-агента (контекст 128k, локальные и облачные модели) — Rust-бэкенд (kwhale-v3/server-rs + dsp), Android 0.1.32+ (kwhale-android), обзорно Desktop/Discord, двухслойная документация (Layer 1 agent/knowledge + Layer 2 overlay), dev-инструменты kwhale-dev / kwhale-dev-mcp и инварианты. Активировать в начале любой работы с исходным кодом KWhale (НЕ для пользовательских плейлистов — для них kwhale-ops).
---

# KWhale Codebase — Навигация для LLM-агента

## 1. Два слоя документации (не смешивать!)

- **Слой 1 (`agent/knowledge/` + `agent/skills/`)** — переносимая публичная документация, автогенерируемые карты и dev-инструменты (`kwhale-dev` / `kwhale-dev-mcp`). Работает на любой машине с локальным git. Главный индекс: `agent/knowledge/INDEX.md`.
- **Слой 2 (локальный оверлей инстанса, обычно `docs/` рядом с репами)** — приватные коннекторы (`kwhale-connectors-local`), реальная инфра/Edge/GPU/ops, журнал инцидентов. Если на новой машине Слоя 2 нет, создайте его командой `kwhale-dev init-overlay`.

## 2. Инструменты быстрой навигации (`kwhale-dev` / `kwhale-dev-mcp`)

Вместо слепого `grep` по 94k+ строк Rust и Kotlin используйте индексированный поиск (MCP-тулы и CLI имеют 1:1 паритет):

| Задача | MCP-тул (`kwhale-dev-mcp`) | CLI (`kwhale-dev`) |
|---|---|---|
| Состояние реп, веток и слоёв 1+2 | `workspace_overview()` | `kwhale-dev overview` |
| Карточка подсистемы + тесты + инварианты | `map_subsystem(name)` | `kwhale-dev subsystem <name>` |
| Трассировка HTTP-ручки (OpenAPI ↔ Rust ↔ SQL ↔ Android) | `trace_endpoint(query)` | `kwhale-dev trace <path>` |
| Поиск символа (функция/структура/класс/тест) | `find_symbol(query, repo?)` | `kwhale-dev symbol <Name>` |
| FTS5 поиск по Слой 1 + Слой 2 + ADR | `search_knowledge(query)` | `kwhale-dev search "<query>"` |
| Какие доки обновить под текущие правки | `docs_targets_for_changes()` | `kwhale-dev targets` |
| Пересобрать авто-карты и SQLite-индекс | `docs_rebuild_maps()` | `kwhale-dev rebuild-maps` |
| Проверка ссылок, штампов и утечек | `docs_verify()` | `kwhale-dev verify` |

## 3. Активные vs Legacy-границы (КРИТИЧНО)

| Репозиторий / путь | Статус | Куда смотреть |
|---|---|---|
| `kwhale-v3/server-rs/` + `dsp/` | **ACTIVE Rust Backend** (`main`, `v3.0.0-beta.1`, Edition 2024, Axum 0.8, sqlx) | `agent/knowledge/rust/*.md`, `agent/knowledge/maps/rust-crates.md` |
| `kwhale-v3/server/app/schema.sql` | **ACTIVE DDL** (вшивается в `kwhale-db` через `include_str!`) | `agent/knowledge/rust/db-schema.md`, `agent/knowledge/maps/db-schema.md` |
| `kwhale-v3/server/app/**/*.py` | **LEGACY / FROZEN** (кроме `schema.sql`) — НЕ править под новые задачи! | — |
| `kwhale-android/` (`main`, `v0.2.1` / `versionCode 43`) | **ACTIVE Android Client** (Compose M3E, Media3 1.7.1, Glance 1.2, OkHttp) | `agent/knowledge/android/*.md`, `agent/knowledge/maps/android-modules.md` |
| `kwhale-android/docs/archive/` | **LEGACY / ARCHIVED** (старые RE-доки) — игнорировать | — |
| `kwhale-desktop/` | Secondary client (Rust + Slint/Adwaita/Qt) | `agent/knowledge/desktop.md` |
| `kwhale-discord/` | Secondary client (Python + Lavalink `compat=1`) | `agent/knowledge/discord.md` |
| `agent/kwhale_agent/dev/` | **ACTIVE Dev Layer** (индексатор, карты, docs CLI/MCP) | `agent/knowledge/INDEX.md` |
| `agent/kwhale_agent/{bridge,importer,mcp_server,playlists}` | User/Playlists contour (не смешивать с dev-слоем) | `agent/skills/kwhale-ops/SKILL.md` |

> **Пути файлов:** при вызове `read`/`edit` всегда передавай **полный путь от корня воркспейса** — например `kwhale-v3/server-rs/crates/kwhale-core/src/normalize.rs`, а не короткий `kwhale-core/src/normalize.rs`.

## 4. Команды проверки (с лимитом ресурсов)

```bash
# Rust backend (юнит-тесты без БД)
cd kwhale-v3/server-rs && CARGO_BUILD_JOBS=4 cargo test --workspace --lib

# Android (юнит-тесты всех 5 модулей)
cd kwhale-android && ./gradlew testDebugUnitTest :core:network:test :core:player:test :core:design:test --max-workers=2

# Agent (User + Dev тесты)
cd agent && .venv/bin/pytest -q

# Документация и карты
kwhale-dev verify
```

## 5. Следующий шаг

- Ищете/чините баг или делаете фичу → загрузите **`kwhale-bugfix-pipeline`**.
- Правите или добавляете коннектор → загрузите **`kwhale-connectors`** (+ Layer 2 `CONNECTORS_LOCAL.md`).
- Закончили правки кода → обновите доки по **`kwhale-docs-author`**.
