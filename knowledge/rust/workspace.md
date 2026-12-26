---
verified_at: 2026-12-26 (server 85e7477)
owns: kwhale-v3/server-rs/Cargo.toml, kwhale-v3/server-rs/Dockerfile*, kwhale-v3/server-rs/.cargo/**
breaks_if: меняется состав крейтов, edition, политика unsafe, Docker build context или команды сборки
layer: public
doc_type: spec
---

# Rust Backend — Workspace, Сборка и Правила (`kwhale-v3/server-rs/`)

Активный бэкенд KWhale v3 написан на **Rust Edition 2024** (`Cargo.toml` workspace в `kwhale-v3/server-rs/`).  
Полная автогенерируемая карта крейтов и LOC: [`../maps/rust-crates.md`](../maps/rust-crates.md).

## 1. Граф зависимостей крейтов (9 публичных + 1 gitignored оверлей)

```
kwhale-server (binary: api / downloader / indexer / replacement / shadow-tee / ...)
  ├── kwhale-api          (Axum 0.8 HTTP, DTO, serializers, /v1, /admin, /share, /embed)
  ├── kwhale-media        (stream, downloader, transcode, lossless PSD, images, gc, upsert, repair)
  ├── kwhale-rec          (indexer, candidates, scoring, mixes, llm, tagger, weekly_releases)
  ├── kwhale-replacement  (engine_v3, verifier, gigaam_ffi, connectors_v3, soulseek, night)
  ├── kwhale-connectors   (Connector trait, HttpCore, dash, external connectors.d/*.toml)
  ├── [opt] kwhale-connectors-local  (gitignored, feature = "local-connectors")
  ├── kwhale-db           (sqlx PgPool, schema.sql include_str!, advisory lock, test-DB guard)
  └── kwhale-core         (Settings/env, auth/scrypt/JWT, dedup, normalize, search_rank, secrets)

kwhale-cli (binary `kwhale`: L2 deployment, kwhale.toml, doctor, backup/restore DR, models)
dsp/kwhale_dsp.py (Python Essentia sidecar claiming `index_jobs(kind='dsp')`)
```

## 2. Критические инварианты и ловушки сборки

1. **`unsafe_code = "deny"` на уровне всего workspace** (`server-rs/Cargo.toml`):
   - Единственное разрешённое место с `unsafe` — `crates/kwhale-replacement/src/gigaam_ffi.rs` (`libtranscribe.so` C ABI, запускается в короткоживущем дочернем процессе). В остальных крейтах `unsafe` сломает компиляцию.
2. **Ловушка `schema.sql` и Docker build context (коммит `85e7477`)**:
   - `crates/kwhale-db/src/schema.rs` вшивает DDL через `include_str!("../../../../server/app/schema.sql")`.
   - Поэтому Docker-сборка обязана использовать **корень `kwhale-v3/`** как build context (а не `kwhale-v3/server-rs/`), а правки схемы БД делаются в `kwhale-v3/server/app/schema.sql` + `kwhale-db/src/schema.rs` (`INLINE_MIGRATIONS`).
3. **Опциональная фича `local-connectors`**:
   - В публичном CI и чистом мирроре крейта `kwhale-connectors-local` нет. Сборка без него работает штатно; код не должен импортировать `kwhale_connectors_local` вне `#[cfg(feature = "local-connectors")]`.
4. **Зависимости системных утилит для интеграционных тестов**:
   - Для медиа-тестов требуются `ffmpeg`, `flac` и `fpcalc` (chromaprint).
   - Для DB-интеграционных тестов требуется PostgreSQL 16 + `pgvector` с отдельной БД `kwhale_test` (`KWHALE_TEST_DATABASE_URL`, см. [`db-schema.md`](db-schema.md)).

## 3. Команды сборки, линтинга и тестов

> При сборке на десктопе/слабом хосте ограничивайте параллелизм: `CARGO_BUILD_JOBS=4` (и на рабочих станциях с `agent-build` — запускайте через него).

```bash
cd kwhale-v3/server-rs

# Быстрая проверка типов без линковки
CARGO_BUILD_JOBS=4 cargo check --workspace --tests

# Линтер (clippy all = warn в Cargo.toml)
CARGO_BUILD_JOBS=4 cargo clippy --workspace --all-targets

# Таргетный юнит-тест конкретного крейта (быстро, без БД)
CARGO_BUILD_JOBS=4 cargo test -p kwhale-core --lib
CARGO_BUILD_JOBS=4 cargo test -p kwhale-media --lib
CARGO_BUILD_JOBS=4 cargo test -p kwhale-rec --lib
CARGO_BUILD_JOBS=4 cargo test -p kwhale-replacement --lib
CARGO_BUILD_JOBS=4 cargo test -p kwhale-connectors --lib

# Весь workspace (юнит-тесты без живого Postgres)
CARGO_BUILD_JOBS=4 cargo test --workspace --lib
```

## 4. Технические ADR рядом с кодом

- `kwhale-v3/server-rs/docs/adr/001-workspace-and-stack.md` — выбор Axum/sqlx и `unsafe = deny`
- `kwhale-v3/server-rs/docs/adr/002-connectors-hybrid-mirror.md` — разделение public/local + `connectors.d`
- `kwhale-v3/server-rs/docs/adr/003-gigaam-ffi-and-dsp-sidecar.md` — GigaAM C ABI + Essentia sidecar
- `kwhale-v3/server-rs/docs/adr/004-metadata-isrc-synthesis.md` — ISRC, `feat.`, синтез канонических метаданных
- `kwhale-v3/server-rs/docs/adr/005-cli-kwhale-toml-and-dr.md` — `kwhale-cli`, `kwhale.toml`, DR-инварианты
