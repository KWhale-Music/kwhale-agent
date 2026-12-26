---
name: kwhale-connectors
domain: dev
description: Полное руководство по коннекторам источников KWhale в Rust-бэкенде (kwhale-v3/server-rs/crates/kwhale-connectors) — контракт Connector trait, авто-регистрация inventory::submit! в kwhale-connectors-local, drop-in external connectors.d/*.toml, HttpCore, StreamDecoder, DASH/HLS, тесты. Использовать при добавлении, правке или отладке коннекторов. Приватная специфика 9 источников живёт в Слое 2 (docs/connectors-local/CONNECTORS_LOCAL.md).
---

# KWhale Connectors — Скилл разработки и отладки (Rust)

## 1. Где что лежит

- **Публичный контракт (Layer 1, публичный миррор):** `kwhale-v3/server-rs/crates/kwhale-connectors/src/`
  - `lib.rs` — `Connector` trait, `ConnectorContext`, `ConnectorRegistry`, `ConnectorFactory`, `StreamDecoder`, `TrackMeta`, `StreamInfo`, `AccountState`, `TIER_*`
  - `httpcore.rs` — `HttpCore`, per-host `throttle()`, `SOURCE_PROXY_*`, `proxy_settings`
  - `dash.rs` — `parse_manifest`, `parse_m3u8`, `assemble_concat`
  - `external.rs` — `ExternalConnector` (`connectors.d/*.toml`, `stdio_json_rpc` / `http_json`)
  - `source_accounts.rs` — `SOURCE_SPECS` (метаданные UI и статусы `S_CONNECTED`/`S_EXPIRED`/`S_ERROR`)
  - `providers.rs` — `get_lyrics`, `itunes_cover`
- **Приватный оверлей (gitignored, только локально):** `kwhale-v3/server-rs/crates/kwhale-connectors-local/`
  - `src/sources/*.rs` — 9 источников, автообнаружение через `build.rs` + `inventory::submit!(ConnectorFactory { .. })`
  - `src/helpers/*.rs` — крипто/кред/ytdlp хелперы
  - **Документация конкретных 9 источников и их ловушек:** **Слой 2** → `docs/connectors-local/CONNECTORS_LOCAL.md` (или `kwhale-dev subsystem connectors-local`).

> **Не правьте** старые Python-коннекторы `kwhale-v3/server/app/connectors_local/` — активный бэкенд на Rust (`server-rs/`).

## 2. Полный публичный плейбук

Перед написанием нового коннектора или правкой контракта прочитай `agent/knowledge/connectors-playbook.md` (содержит полную сигнатуру `Connector` trait, оба способа подключения — `inventory::submit!` и `connectors.d/*.toml`, работу с `ConnectorContext` / `HttpCore` / `StreamDecoder`, типовые ловушки).

## 3. Проверочный чеклист при правке коннектора

1. Секреты/токены читаются и обновляются только через `ctx.get_payload(name)` / `ctx.update_payload(name, val)` (AES-GCM в `source_accounts`), никогда не логируются и не хардкодятся.
2. Все сетевые запросы идут через `ctx.httpcore.client(self.name())` и `ctx.httpcore.throttle(host)`.
3. При изменении приватного коннектора не утекает код в публичные крейты (публичная сборка без `feature = "local-connectors"` обязана компилироваться!).
4. Прогнать тесты:
   ```bash
   cd kwhale-v3/server-rs
   CARGO_BUILD_JOBS=4 cargo test -p kwhale-connectors
   CARGO_BUILD_JOBS=4 cargo test -p kwhale-connectors-local   # если присутствует
   ```
5. Если добавили новый локальный источник или выявили новую ловушку API — зафиксируйте в Слое 2:
   ```bash
   kwhale-dev append --kind connector_note --title "<source>: <summary>" --body "..." --files ...
   kwhale-dev rebuild-maps
   ```
