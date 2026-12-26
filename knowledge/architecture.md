---
verified_at: 2026-12-26 (server 85e7477 · android d7fd983 · desktop 31f0328 · discord dac09ae)
owns: kwhale-v3/server-rs/Cargo.toml, kwhale-android/settings.gradle.kts, ecosystem boundaries
breaks_if: меняется топология сервисов, основной стек сервера/клиентов или границы репозиториев
layer: public
doc_type: spec
---

# KWhale — Архитектура экосистемы

Self-hosted музыкальный сервер с агрегированным поиском по внешним источникам, единой локальной библиотекой, рекомендательным движком, детерминированным replacement-пайплайном v3 и нативными клиентами.

## 1. Карта компонентов

```
                    ┌─────────────────────────────────────────┐
                    │         HTTP API /v1, /share, /admin     │
                    └────────────────────▲────────────────────┘
        ┌───────────────┬────────────────┼────────────────┬───────────────┐
        │               │                │                │               │
  kwhale-android   kwhale-desktop   kwhale-discord   kwhale-agent    WebUI (/admin,
  (Kotlin/Compose  (Rust/Slint/     (Python/Lavalink (User MCP 32    /share, /embed)
   Media3/Glance)   Adw/Qt)          voice bot)       tools)
        │
        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                     kwhale-v3/server-rs (Rust Edition 2024)                  │
│  Single binary `kwhale-server` with roles:                                   │
│    • api          — Axum 0.8 HTTP server (`kwhale-api`)                      │
│    • downloader   — background track download & transcode (`kwhale-media`)   │
│    • indexer      — tags, audio & text embeddings (`kwhale-rec`)             │
│    • replacement  — deterministic v3 + GigaAM FFI + Soulseek                 │
│    • shadow-tee   — read-only mirror proxy for zero-downtime cutover         │
│    • migrate / repair / transcode / quality / gigaam-encode / eval-rec       │
├──────────────────────────────────────────────────────────────────────────────┤
│  Sidecars & State:                                                           │
│    • PostgreSQL 16 + pgvector (`kwhale-db`, DDL: `server/app/schema.sql`)    │
│    • `dsp/kwhale_dsp.py` — Essentia BPM/energy/danceability/valence worker   │
│    • `slskd` — Soulseek daemon for lossless / uncensored replacement         │
│    • `embeddings` service — OpenAI-compatible text embedding endpoint        │
└──────────────────────────────────────────────────────────────────────────────┘
```

## 2. Границы ответственности (чего система НЕ делает)

- **Один origin для медиа и картинок**: клиенты никогда не получают прямые CDN URLs внешних площадок — только `/v1/tracks/{id}/stream*` и `/v1/images/{id}?size=`.
- **Никаких версионных адаптеров API**: единственный публичный контракт — `/v1` (`kwhale-android/api/openapi.yaml`); старый `/api/v1` удалён.
- **Нет Redis/Celery**: все очереди (`download_jobs`, `index_jobs`, `replacement_jobs`) живут в PostgreSQL с `FOR UPDATE SKIP LOCKED` / атомарным claim.
- **Приватные коннекторы изолированы**: `kwhale-connectors-local/` находится в `.gitignore` и не попадает в публичный миррор; публичный `kwhale-connectors` даёт контракт `Connector` + runtime drop-in `connectors.d/*.toml`.
- **Legacy Python (`kwhale-v3/server/`) заморожен**: новые фичи и багфиксы делаются в `kwhale-v3/server-rs/`. **Единственное исключение**: `kwhale-v3/server/app/schema.sql` остаётся единым каноническим DDL, который `kwhale-db/src/schema.rs` вшивает через `include_str!`.

## 3. Главные сквозные инварианты

| ID | Инвариант | Где проверяется |
|---|---|---|
| `INV-1` | Один `Track` может иметь много `track_sources`; дедупликация по ISRC + нормализованному `identity_hash` + `DURATION_TOLERANCE_SEC` | `kwhale-core/src/{dedup,identity,normalize}.rs`, `kwhale-media/src/upsert.rs` |
| `INV-2` | GC никогда не удаляет треки, защищённые `favorites`, `playlist_tracks`, локальными загрузками или активными `replacement_jobs` | `kwhale-media/src/gc.rs`, `kwhale-media/tests/q9_and_gc_integration.rs` |
| `INV-3` | Refresh token ротируется при каждом использовании; старый токен немедленно аннулируется | `kwhale-api/src/routes/auth.rs`, `kwhale-core/src/auth.rs` |
| `INV-4` | Тесты БД никогда не трогают боевую базу `kwhale` — жёсткий guard `assert_test_db_url` | `kwhale-db/src/lib.rs` |
| `INV-5` | `unsafe_code = "deny"` по всему Rust workspace; единственное исключение — `gigaam_ffi.rs` в дочернем процессе | `server-rs/Cargo.toml`, `kwhale-replacement/src/gigaam_ffi.rs` |
| `INV-6` | Android не разлогинивает пользователя при сетевом обрыве — только при явном 401-отказе refresh | `kwhale-android/core/network/.../Interceptors.kt`, `AuthInterceptorTest.kt` |
| `INV-7` | При замене файла трека (`replacedTracks` в `/v1/library/revision`) клиент очищает кеш и добавляет `X-Bypass-Edge: 1` на 14 дней | `ReplacedTrackStore.kt`, `PlaybackCache.kt`, `ReplacedTrackStoreTest.kt` |

## 4. Два контура репозитория `agent/`

- **User / Playlists (`kwhale-agent-mcp`)**: работа пользователя с аккаунтом, плейлистами и библиотекой через HTTP `/v1` (`skills/kwhale-ops`, `skills/kwhale-api`).
- **Dev / Codebase (`kwhale-dev` + `kwhale-dev-mcp`)**: навигация по исходникам, индексация, авто-карты, трассировка эндпоинтов, документирование и генерация Слоя 2 (`agent/knowledge/`, `skills/kwhale-{codebase,bugfix-pipeline,connectors,proxy,docs-author}`).
