---
verified_at: 2026-12-26 (server 85e7477)
owns: kwhale-v3/server/app/schema.sql, kwhale-v3/server-rs/crates/kwhale-db/**
breaks_if: меняются таблицы БД, inline-миграции, advisory lock или test-DB guard
layer: public
doc_type: spec
---

# Rust Backend — База данных и миграции (`kwhale-db` + `schema.sql`)

Крейт `kwhale-v3/server-rs/crates/kwhale-db/` отвечает за пул PostgreSQL (`sqlx` + `pgvector`), идемпотентный bootstrap схемы и защиту боевой БД в тестах.  
Полный автогенерируемый перечень всех 55 таблиц и view: [`../maps/db-schema.md`](../maps/db-schema.md).

## 1. Ключевые файлы и механизмы

- **`kwhale-v3/server/app/schema.sql`** — единый канонический DDL. **Единственный активный файл в legacy-папке `server/`**, потому что `kwhale-db/src/schema.rs` включает его на этапе компиляции:
  ```rust
  const SCHEMA_SQL: &str = include_str!("../../../../server/app/schema.sql");
  ```
- **`kwhale-db/src/schema.rs::apply_schema(pool)`**:
  - Берёт PostgreSQL advisory lock (`SCHEMA_ADVISORY_LOCK_KEY = 748_210_033`), чтобы параллельный старт `api` / `downloader` / `indexer` / `replacement` не гонялся при миграции.
  - Дропает устаревшие materialized views (`DROP_STALE_MV_V1_DDL`), прогоняет `SCHEMA_SQL`, затем идемпотентные `INLINE_MIGRATIONS` (`ALTER TABLE ... ADD COLUMN IF NOT EXISTS`) и фиксирует одноразовые флаги в `schema_flags`.
- **`kwhale-db/src/pool.rs::connect_pool`**: настраивает `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_STATEMENT_TIMEOUT_MS` (из `kwhale-core::config::Settings`).
- **`kwhale-db/src/lib.rs` (Test-DB Guard)**:
  - `PROD_DB_NAME = "kwhale"`, `DEFAULT_TEST_DB_NAME = "kwhale_test"`.
  - `assert_test_db_url` / `assert_test_db_name` **жёстко запрещают** интеграционным тестам подключаться к базе с именем `kwhale`.

## 2. Домены схемы (55 таблиц/объектов)

| Домен | Основные таблицы | Ключевые связи / примечания |
|---|---|---|
| **Пользователи и доступ** | `users`, `invites`, `refresh_tokens`, `idempotency_keys` | `refresh_tokens` хранит SHA-256 хеш; `invites` — invite-only регистрация |
| **Каталог и дедупликация** | `tracks`, `track_sources`, `track_source_metadata`, `source_metadata_priority`, `artists`, `track_artists`, `artist_sources`, `artist_sync_state`, `albums`, `album_sources` | Один `tracks.id` → много `track_sources` (разные коннекторы/качества); `last_seen_at` используется GC |
| **Библиотека и плейлисты** | `favorites`, `dislikes`, `favorite_albums`, `favorite_artists`, `playlists`, `playlist_tracks`, `playlist_follows`, `weekly_release_playlists` | `favorites` и `playlist_tracks` пинят треки от удаления GC |
| **Медиа, кеш и релизы** | `download_jobs`, `track_quality`, `images`, `image_variants`, `search_cache`, `search_history`, `app_releases`, `service_status`, `source_accounts`, `proxy_settings` | `source_accounts` шифруется AES-GCM (`kwhale-core/src/secrets.rs`) |
| **Рекомендации и pgvector** | `events`, `user_onboarding`, `track_features`, `rec_feature_stats`, `user_mood_profiles`, `track_emb_text`, `track_emb_audio`, `index_jobs`, `scoring_profiles`, `track_enrichment_proposals` | Materialized views: `mv_user_track_stats`, `mv_user_artist_stats`, `mv_item_cooccurrence` |
| **Replacement v3 и цензура** | `censorship_reports`, `replacement_jobs`, `replacement_candidates`, `replacement_pairs`, `replacement_decisions`, `track_versions` | `track_versions` / `replacement_decisions` питают `replacedTracks` в `/v1/library/revision` |
| **Шеринг и виджеты** | `share_links`, `share_clicks`, `embed_widgets`, `embed_widget_tracks` | TTL 7 дней у `share_links`; `embed_widgets` хранит `allowed_origins` |

## 3. Как безопасно менять схему

1. Добавьте новую таблицу/индекс с `IF NOT EXISTS` в `kwhale-v3/server/app/schema.sql`.
2. Если добавляете колонку в существующую таблицу, продублируйте `ALTER TABLE ... ADD COLUMN IF NOT EXISTS ...` в `INLINE_MIGRATIONS` внутри `kwhale-db/src/schema.rs` (для уже существующих БД).
3. Прогоните `cargo test -p kwhale-db` (на `kwhale_test`) и обновите авто-карту `kwhale-dev rebuild-maps`.
