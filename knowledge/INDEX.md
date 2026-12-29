---
verified_at: 2026-12-29 (server ad37457 v3.0.0-beta.1 · android 3869868 v0.2.1 · desktop 31f0328 · discord dac09ae)
owns: agent/knowledge/ (Layer 1 portable knowledge base)
breaks_if: добавляется новая подсистема, меняется структура слоёв 1/2 или ключевые точки входа
layer: public
doc_type: index
---

# KWhale Dev Knowledge Base — Layer 1 (Portable)

Главная точка входа для локальных и облачных LLM-агентов (оптимизировано под контекст 128k).

> **Двухслойная модель документации**
> - **Слой 1 (`agent/knowledge/` + `agent/skills/`)** — переносимая публичная база знаний, автогенерируемые карты кода/роутов/БД/экранов и дев-инструменты `kwhale-dev` / `kwhale-dev-mcp`. Работает на любой машине с локальным git.
> - **Слой 2 (локальный оверлей инстанса, по умолчанию `docs/` в корне воркспейса)** — приватные коннекторы (`kwhale-connectors-local`), реальный деплой/Edge/ops и журнал инцидентов конкретного инстанса. Создаётся в любом инстансе командой `kwhale-dev init-overlay`.

## Быстрый старт для локальной модели (поиск бага / фичи)

1. Не делай слепой `grep` по 94k+ строк Rust и Kotlin. Сначала вызови:
   - `kwhale-dev overview` (или MCP `workspace_overview`) — проверить ветки, слои 1+2.
   - `kwhale-dev subsystem <name>` / `kwhale-dev trace <route>` / `kwhale-dev search "<symptom>"` / `kwhale-dev symbol <Name>`.
2. Прочитай **1–2 профильные карточки** ниже (каждая ≤250 строк) и авто-карту в `maps/`.
3. Работай строго по пайплайну [`../skills/kwhale-bugfix-pipeline/SKILL.md`](../skills/kwhale-bugfix-pipeline/SKILL.md).
4. После правок кода обнови доки по [`../skills/kwhale-docs-author/SKILL.md`](../skills/kwhale-docs-author/SKILL.md): `kwhale-dev targets` → правка / `kwhale-dev rebuild-maps` → `kwhale-dev verify`.

> **LEGACY-граница (не путать!)**
> Активный бэкенд — **Rust (`kwhale-v3/server-rs/` + `dsp/`, релиз `v3.0.0-beta.1` на `main`)**. Старый Python в `kwhale-v3/server/` заморожен (`LEGACY / DO NOT EDIT`), **кроме одного файла**: `kwhale-v3/server/app/schema.sql`, который `kwhale-db` вшивает на этапе компиляции через `include_str!`. Активный Android — ветка `main` (`v0.2.1`, `versionCode 43`).

## Карта документов Слоя 1

### Сквозные документы
| Файл | Что внутри |
|---|---|
| [`architecture.md`](architecture.md) | Архитектура экосистемы, границы компонентов, ключевые инварианты |
| [`api-contract.md`](api-contract.md) | Протокол `/v1`, `/admin/api`, `/share`, `/share/embed`, auth/refresh, `replacedTracks`, RFC 7807 |
| [`symptoms.md`](symptoms.md) | Быстрая таблица **«Симптом бага → файл, символ, тест»** (Rust + Android) |
| [`connectors-playbook.md`](connectors-playbook.md) | Публичный контракт `kwhale-connectors`, `HttpCore`, `inventory::submit!`, drop-in `connectors.d/*.toml` |
| [`docs-manifest.yaml`](docs-manifest.yaml) | Машиночитаемый реестр владения (`owns` globs + `subsystems`) для агентов |

### Rust Backend (`kwhale-v3/server-rs/` + `dsp/`)
| Файл | Подсистема |
|---|---|
| [`rust/workspace.md`](rust/workspace.md) | 10 крейтов, `unsafe_code = "deny"`, `schema.sql` ловушка, сборка и тесты |
| [`rust/api-routes.md`](rust/api-routes.md) | `kwhale-api`: `AppState`, extractors, middleware, serializers, search/share/embed/admin |
| [`rust/db-schema.md`](rust/db-schema.md) | `kwhale-db`: пул, advisory lock, 55 таблиц/view по доменам, `assert_test_db_url` |
| [`rust/auth-media-stream.md`](rust/auth-media-stream.md) | `kwhale-core` (auth/dedup/rank/secrets) + `kwhale-media` (stream/download/transcode/lossless/gc) |
| [`rust/recommendations.md`](rust/recommendations.md) | `kwhale-rec` (indexer/candidates/scoring/mixes/llm/tagger/weekly) + `dsp/kwhale_dsp.py` |
| [`rust/replacement-dsp.md`](rust/replacement-dsp.md) | `kwhale-replacement` v3: GigaAM FFI, Soulseek/slskd, verifier, night window, `replacedTracks` |
| [`rust/cli-ops.md`](rust/cli-ops.md) | Роли `kwhale-server`, команды `kwhale-cli` (включая `updater.rs` / SemVer / GHCR / APK updater), `kwhale.toml`, DR, shadow-tee |

### Android Client `v0.2.x` (`kwhale-android/`)
| Файл | Подсистема |
|---|---|
| [`android/architecture.md`](android/architecture.md) | 5 Gradle-модулей, граф зависимостей, версии стека, `KwhaleApp`, Compose stability |
| [`android/network-auth.md`](android/network-auth.md) | `KwhaleApi`, `ApiClient` (OkHttp), `HostPolicyInterceptor`, `AuthInterceptor`, AES-GCM `TokenStore` |
| [`android/player-cache-offline.md`](android/player-cache-offline.md) | `Media3Player`, `PlaybackService`, `QueuePlanner`, `PlaybackCache`, `ReplacedTrackStore`, WorkManager |
| [`android/ui-m3-widget.md`](android/ui-m3-widget.md) | M3 Expressive (`core:design`), `KwhaleRoot`, `PlayerScreen`, `PlayerPalette`, Glance 1.2 3-button widget |
| [`android/testing-release.md`](android/testing-release.md) | Юнит-тесты (20 файлов), `RustContractTest`, `AppUpdater`, единая release-подпись APK |

### Второстепенные клиенты (обзор)
| Файл | Клиент |
|---|---|
| [`desktop.md`](desktop.md) | `kwhale-desktop` (Linux Rust + Slint / Adwaita / Qt, `kwhale-audio`, MPRIS, Flatpak) |
| [`discord.md`](discord.md) | `kwhale-discord` (Discord-бот, Lavalink/`compat=1`, fallback-очередь, stale playlist cache) |

### Автогенерируемые карты (`kwhale-dev rebuild-maps`)
- [`maps/rust-crates.md`](maps/rust-crates.md) · [`maps/api-routes.md`](maps/api-routes.md) · [`maps/db-schema.md`](maps/db-schema.md) · [`maps/android-modules.md`](maps/android-modules.md) · [`maps/desktop-discord.md`](maps/desktop-discord.md)
