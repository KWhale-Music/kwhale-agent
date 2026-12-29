---
verified_at: 2026-12-29 (server ad37457 v3.0.0-beta.1)
owns: kwhale-v3/server-rs/crates/kwhale-replacement/**
breaks_if: меняются алгоритм replacement v3, GigaAM FFI, Soulseek-адаптеры, ночное окно или пороги verifier
layer: public
doc_type: spec
---

# Rust Backend — Replacement Pipeline v3, GigaAM FFI и Soulseek (`kwhale-replacement`)

Крейт `kwhale-v3/server-rs/crates/kwhale-replacement/` (~12.6k LOC) — нативная Rust-реализация **детерминированного replacement-слоя v3** (без LLM/STT/RoFormer): замена цензурированных треков (`censorship`), неверных версий (`wrong_version`) и низкокачественных файлов (`quality_scan`) на верифицированные оригиналы.

## 1. Архитектура и модули `kwhale-replacement/src/`

| Файл | Ответственность и ключевые символы |
|---|---|
| `worker.rs` | Standalone loop (`max_concurrent=1`): `recover_interrupted_jobs`, `claim_next_job`, `run_worker`, `set_status` → `service_status` |
| `night.rs` | Планировщик ночного окна: `is_night_window`, `current_night_start_utc`, `enqueue_nightly_quality_jobs`, `NIGHT_QUEUE_PRIORITY = 50`, `user_queue_active_count` |
| `engine_v3.rs` | Ядро пайплайна (`process_job_v3`, `ClaimedJob`): сбор референсных метаданных → поиск кандидатов по источникам → prefilter (`prefilter_reason`, `mode_duration_tol`) → приоритезация (`priority_score`, `real_quality_rank`, `round_robin_sources`) → скачивание → верификация → атомарная замена файла + запись `track_versions`/`replacement_decisions` |
| `metadata_ref.rs` | `CATALOG_SOURCES`, `CatalogCard`, `RegistryCatalogSearcher`, `normalize_isrc`, `clean_title_for_search` — эталонные метаданные/длительность |
| `selection.rs` | Фильтрация версий (`VERSION_WORDS`: live/remix/instrumental/clean/sped up и т.д.), `has_version_word`, `title_sim`, `artist_sim` |
| `connectors_v3.rs` | Адаптеры источников (включая `SoulseekAdapter`, `normalize_slskd_api_base`, `peer_sort_key`, `SourceHealth`, `SearchOutcome`, `DownloadOutcome`) с раздельными очередями загрузок по источнику и авто-восстановлением `slskd` |
| `soulseek_client.rs` | `locate_local_file`, `reconcile_transfers` (`ReconcileCounts`) — очистка зависших трансферов в `slskd` |
| `verifier.rs` | Детерминированная аудио-верификация (`PARAMS_VERSION`, `Matrix2D`, `l2norm_rows`, `CurveParams`): сравнение фоновых SSL-эмбеддингов GigaAM (`GIGAAM_MIN_BG_COS`, `GIGAAM_QUALITY_MIN_BG_COS`) + корреляция басовой огибающей (`GIGAAM_MIN_BASS_CORR`) + длительность (`REPLACEMENT_WV_DUR_TOL_S`, `REPLACEMENT_Q_DUR_TOL_S`) |
| `gigaam_ffi.rs` | **Единственный модуль с `unsafe` во всём workspace:** C ABI к `libtranscribe.so` (`LoadParams`, `SessParams`, `RunParams`, `run_encode_manifest`), чистый Rust WAV16 и `.npy`/`.npz` I/O |
| `media_utils.rs` | `ffprobe_info`, `sha256_file`, `tail_rms_db` |
| `scripts/kwhale-shazam` | Вспомогательный Shazam/AcoustID CLI (`RetryClient`, нормализация `socks5h://` → `socks5://` с `rdns=True` для `aiohttp_socks`), контур метаданных `wrong_metadata` (алиас legacy `bad_quality`) |

## 2. Ключевые инварианты

1. **Изоляция VRAM через дочерний процесс (ADR 003):**
   - `gigaam_ffi.rs` НЕ запускается напрямую в долгоживущем процессе воркера на постоянной основе для больших батчей: воркер спавнит короткоживущий child-процесс `kwhale-server gigaam-encode --manifest <path>`. При завершении процесса ОС гарантированно освобождает 100% VRAM и ggml-арен.
2. **Единое ночное окно (`REPLACEMENT_NIGHT_ENABLED=true`):**
   - `worker.rs` и `night.rs` гейтят все `queued`-задачи окном `[REPLACEMENT_NIGHT_START_HOUR, REPLACEMENT_NIGHT_END_HOUR)` с учётом `REPLACEMENT_NIGHT_UTC_OFFSET_HOURS` (поддерживается переход через полночь, например `22:00–00:00` или `02:00–07:00`).
3. **Уведомление клиентов о замене (`replacedTracks`):**
   - После подмены аудиофайла на диске обязательно инвалидируется серверный stream/transcode кеш и фиксируется запись, попадающая в `GET /v1/library/revision` → `replacedTracks`, чтобы Android эвиктил `PlaybackCache` и добавил `X-Bypass-Edge: 1` на 14 дней.
4. **Изоляция очередей `slskd`:**
   - Таймауты медленных пиров (`SLSK_PEER_STALL_TIMEOUT_S`, `SLSK_PEER_TOTAL_TIMEOUT_S`) не должны «морить голодом» поиск Soulseek (`SLSK_SEARCH_INTERVAL_S`); учитывайте обработку `403` на `GET/PUT /server` в `slskd 0.26.2` с readwrite API-ключом.

## 3. Тестирование

```bash
cd kwhale-v3/server-rs
CARGO_BUILD_JOBS=4 cargo test -p kwhale-replacement --lib
# Интеграционные тесты (требуют ffmpeg + kwhale_test DB):
CARGO_BUILD_JOBS=4 cargo test -p kwhale-replacement --test replacement_v3_integration
```
