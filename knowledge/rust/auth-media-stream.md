---
verified_at: 2026-12-29 (server ad37457 v3.0.0-beta.1)
owns: kwhale-v3/server-rs/crates/kwhale-core/**, kwhale-v3/server-rs/crates/kwhale-media/**
breaks_if: меняются алгоритмы auth/dedup/normalize/rank или стриминг, скачивание, транскод, lossless PSD и GC
layer: public
doc_type: spec
---

# Rust Backend — Core (`kwhale-core`) и Media/Streaming (`kwhale-media`)

Два фундаментальных бизнес-крейта: `kwhale-core` (чистая доменная логика без БД/HTTP-фреймворков) и `kwhale-media` (файлы на диске, стриминг, загрузка, транскод, обложки, GC и upsert каталога).

## 1. `kwhale-core/src/` (чистая логика — идеально для быстрых юнит-тестов)

| Файл | Ответственность и главные символы | Типовые баги / инварианты |
|---|---|---|
| `auth.rs` | `hash_password`/`verify_password` (`scrypt`), `AccessClaims` (JWT), `hash_token`, `generate_refresh_token` | `password_needs_rehash` при смене параметров; `JWT_SECRET` проверяется `validate_security` |
| `config.rs` | `Settings::from_env()` (~94 env vars), `validate_security()`, `enc_key_material()`, `normalize_database_url()` | При `STRICT_SECRETS=true` падает на дефолтных/слабых секретах |
| `secrets.rs` | `encrypt_text` / `decrypt_text` (AES-256-GCM для `source_accounts`) | Ключ берётся из `ACCOUNTS_ENC_KEY` → `enc_key_material()` |
| `normalize.rs` | `normalize_text`, `extract_featured_artists`, `strip_version_junk`, `split_artists`, `is_protected_compound_artist`, `sanitize_cover_url` | Составные имена артистов (например, `"Tyler, The Creator"`) защищены `is_protected_compound_artist` от расщепления по запятой! |
| `identity.rs` | `clean_title_and_participants`, `primary_artist_key`, `identity_hash`, `same_recording`, `DURATION_TOLERANCE_SEC` | Определяет, являются ли два трека одной записью |
| `dedup.rs` | `DedupGroup`, `track_identity_key`, `normalize_title`/`normalize_artist` | Слияние кандидатов из 9 источников в один `Track` |
| `search_rank.rs` | `sequence_matcher_ratio`, `match_score`, `track_score`, `album_score` | Ранжирование выдачи `/v1/search` |
| `genres.rs` | `GENRE_FAMILIES`, `genre_families`, `normalize_genres`, `genre_slug` | Нормализация жанров для рекомендаций и фильтрации |

## 2. `kwhale-media/src/` (файлы, стриминг, кеши, GC)

| Файл | Ответственность и главные символы | Инварианты и ловушки |
|---|---|---|
| `stream.rs` | `parse_single_range`, `mime_for_path`, `find_cached_stream`, `invalidate_cached_stream`, `evict_stream_cache`, `LocalStreamTarget` | Range-запросы обязаны возвращать `206` с корректным `Content-Range`; при замене файла вызывать `invalidate_cached_stream` |
| `transcode.rs` | `TranscodeManager`, `normalize_quality` (`opus96`/`opus160`/`original`), `representation_header`, `transcode_path` | Транскод-кеш версионируется `TRANSCODE_VERSION`; path-разделённые роуты `/stream/{quality}` для совместимости с CDN/Edge |
| `downloader.rs` | `enqueue`, `enqueue_if_needed`, `reconcile_missing`, `run_worker`, `MAX_ATTEMPTS` | Воркер `kwhale-server downloader`; скачивает, тегирует, проверяет качество, ставит в `index_jobs` |
| `upsert.rs` | `normalize_isrc`, `is_preview_mismatch`, `synthesize_canonical_metadata`, `expand_artists_non_shrinking`, `upsert_track_metas` | **ADR 004:** `expand_artists_non_shrinking` не позволяет бедному источнику затереть уже найденных `feat.`-артистов; `is_preview_mismatch` отсекает 30-сек превью |
| `lossless.rs` + `quality.rs` | `AudioQuality`, `TIER_*`, PSD FFT-анализ (`PSD_SR`, `PSD_NFFT`, `CUTOFF_MIN_HZ`, `CUTOFF_DROP_DB`) | Детекция фейкового FLAC (апскейл из MP3 с обрезанным спектром) |
| `tagging.rs` + `fingerprint.rs` | `Canonical`, `file_path`, `parse_lrc_times`, `detect_audio_mime`, AcoustID/Chromaprint `resolve` | Канонические пути в `MUSIC_DIR`, санитизация сегментов пути (`sanitize_segment`) |
| `images.rs` | `image_id_for_url`, `size_edge` (`sm`/`md`/`lg`), `encode_rgb_webp`, `render_placeholder_png`, `PLACEHOLDER_ID` | Обложки кешируются в `images`/`image_variants` с TTL `IMAGE_CACHE_TTL_DAYS` |
| `gc.rs` + `maintenance.rs` | `run_gc`, `purge_search_cache`, очистка `artist_sync_state` (`COALESCE(expires_at, finished_at, started_at)`), `spawn_background` | **INV-2:** никогда не трогает треки из `favorites`, `playlist_tracks`, скачанные или активные `replacement_jobs`; соблюдает `UNLIKE_GRACE_DAYS` и `EPHEMERAL_TTL_DAYS` |
| `repair.rs` | `run_repair` (`--merge-isrc`, `--enrich-metadata`, `--dry-run`) | Слияние дубликатов по ISRC и дообогащение метаданных |
| `share_card.rs` | `ShareCardInput`, `MonetScheme`, `contrast_ratio`, генерация OG-карточек `CARD_W × CARD_H` | Чистый Rust рендер (`image` + `ab_glyph`) с проверкой контраста |

## 3. Тестирование

```bash
cd kwhale-v3/server-rs
CARGO_BUILD_JOBS=4 cargo test -p kwhale-core --lib
CARGO_BUILD_JOBS=4 cargo test -p kwhale-media --lib
# Интеграционный тест GC/Q9 (требует kwhale_test DB):
CARGO_BUILD_JOBS=4 cargo test -p kwhale-media --test q9_and_gc_integration
```
