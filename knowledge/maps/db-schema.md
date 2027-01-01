---
verified_at: 2027-01-01 · server 392d48b · android 28c7733 · desktop 623b076 · discord 154a2a7 · agent 6fb50d1
owns: kwhale-v3/server/app/schema.sql, kwhale-v3/server-rs/crates/kwhale-db/src/schema.rs
breaks_if: добавляется таблица, колонка или materialized view в schema.sql
layer: public
doc_type: map
---

# Auto-Generated Map: PostgreSQL Schema (`schema.sql`)

> Generated deterministically by `kwhale-dev rebuild-maps`. Do not edit inside `auto` markers.

<!-- auto:start:db_schema -->
Canonical DDL: `kwhale-v3/server/app/schema.sql` (embedded at compile time into `kwhale-db/src/schema.rs` via `include_str!`).

| Object | Kind | Line | Key columns |
|---|---|---:|---|
| `users` | table | 73 | `id`, `username`, `password_hash`, `created_at` |
| `tracks` | table | 80 | `id`, `title`, `artists`, `album`, `duration_sec`, `isrc` (+11) |
| `track_sources` | table | 132 | `id`, `track_id`, `connector`, `external_id`, `quality_tier`, `mime` (+4) |
| `favorites` | table | 149 | `user_id`, `track_id`, `created_at` |
| `download_jobs` | table | 159 | `id`, `track_id`, `status`, `error`, `attempts`, `created_at` (+1) |
| `track_quality` | table | 174 | `track_id`, `local_source_id`, `file_path`, `container`, `codec`, `bitrate_kbps` (+9) |
| `search_cache` | table | 198 | `cache_key`, `connector`, `result_json`, `expires_at` |
| `artists` | table | 210 | `id`, `name`, `cover_url`, `genre`, `last_seen_at` |
| `track_artists` | table | 222 | `track_id`, `artist_id` |
| `artist_sources` | table | 229 | `id`, `artist_id`, `connector`, `external_id`, `available`, `updated_at` |
| `artist_sync_state` | table | 240 | `artist_id`, `status`, `started_at`, `finished_at`, `expires_at`, `track_count` (+2) |
| `albums` | table | 252 | `id`, `title`, `artist_id`, `year`, `release_date`, `cover_url` (+2) |
| `album_sources` | table | 265 | `id`, `album_id`, `connector`, `external_id`, `available`, `updated_at` |
| `favorite_albums` | table | 283 | `user_id`, `album_id`, `created_at` |
| `favorite_artists` | table | 291 | `user_id`, `artist_id`, `created_at` |
| `playlists` | table | 301 | `id`, `user_id`, `name`, `description`, `is_system`, `source` (+3) |
| `weekly_release_playlists` | table | 315 | `user_id`, `playlist_id`, `updated_at` |
| `playlist_tracks` | table | 321 | `playlist_id`, `track_id`, `position`, `added_at` |
| `dislikes` | table | 332 | `user_id`, `track_id`, `created_at` |
| `playlist_follows` | table | 344 | `user_id`, `playlist_id`, `created_at` |
| `source_accounts` | table | 359 | `connector`, `kind`, `payload_enc`, `profile`, `status`, `enabled` (+2) |
| `invites` | table | 377 | `id`, `token_hash`, `created_by`, `created_at`, `expires_at`, `used_by` (+2) |
| `refresh_tokens` | table | 388 | `id`, `user_id`, `token_hash`, `device_id`, `created_at`, `expires_at` (+1) |
| `track_source_metadata` | table | 399 | `track_id`, `connector`, `external_id`, `title`, `artists`, `album` (+11) |
| `source_metadata_priority` | table | 420 | `connector`, `priority` |
| `images` | table | 429 | `id`, `source_url`, `mime`, `data`, `width`, `height` (+4) |
| `image_variants` | table | 445 | `image_id`, `size`, `mime`, `data`, `etag` |
| `events` | table | 454 | `id`, `user_id`, `type`, `track_id`, `playback_id`, `payload` (+2) |
| `search_history` | table | 467 | `id`, `user_id`, `query`, `created_at` |
| `idempotency_keys` | table | 475 | `user_id`, `endpoint`, `key`, `response`, `created_at` |
| `censorship_reports` | table | 486 | `id`, `user_id`, `track_id`, `reason`, `comment`, `position_ms` (+3) |
| `app_releases` | table | 503 | `id`, `version_code`, `version_name`, `notes`, `file_path`, `sha256` (+2) |
| `service_status` | table | 515 | `name`, `status`, `message`, `updated_at` |
| `user_onboarding` | table | 533 | `user_id`, `genres`, `artists`, `artist_ids`, `updated_at` |
| `proxy_settings` | table | 542 | `id`, `enabled`, `default_proxy`, `overrides`, `updated_at` |
| `track_features` | table | 608 | `track_id`, `bpm`, `beat_confidence`, `key`, `mode`, `loudness_lufs` (+30) |
| `rec_feature_stats` | table | 648 | `id`, `stats`, `updated_at` |
| `user_mood_profiles` | table | 654 | `user_id`, `preset`, `audio_centroid`, `pos_count`, `neg_count`, `updated_at` |
| `track_emb_text` | table | 664 | `track_id`, `model_version`, `vec`, `indexed_at` |
| `track_emb_audio` | table | 672 | `track_id`, `model_version`, `vec`, `indexed_at` |
| `index_jobs` | table | 680 | `id`, `track_id`, `kind`, `model_version`, `status`, `attempts` (+3) |
| `scoring_profiles` | table | 694 | `label`, `params`, `version`, `updated_at` |
| `mv_user_track_stats` | materialized_view | 706 | — |
| `mv_user_artist_stats` | materialized_view | 758 | — |
| `mv_item_cooccurrence` | materialized_view | 774 | — |
| `track_enrichment_proposals` | table | 812 | `id`, `track_id`, `user_id`, `proposed`, `source`, `status` (+2) |
| `share_links` | table | 828 | `id`, `kind`, `entity_id`, `created_by`, `title`, `subtitle` (+8) |
| `share_clicks` | table | 847 | `id`, `share_id`, `platform`, `created_at` |
| `embed_widgets` | table | 856 | `id`, `kind`, `entity_id`, `title`, `subtitle`, `image_id` (+8) |
| `embed_widget_tracks` | table | 875 | `widget_id`, `track_id`, `position`, `edge_warmed_at`, `edge_warm_error` |
| `replacement_jobs` | table | 887 | `id`, `track_id`, `report_id`, `kind`, `state`, `priority` (+15) |
| `replacement_candidates` | table | 926 | `id`, `job_id`, `batch_no`, `source`, `external_ref`, `title` (+19) |
| `replacement_pairs` | table | 955 | `id`, `job_id`, `candidate_id`, `pass`, `v1_sha`, `cand_sha` (+9) |
| `replacement_decisions` | table | 974 | `id`, `job_id`, `batch_no`, `stage`, `candidate_ids`, `best_candidate_id` (+11) |
| `track_versions` | table | 994 | `id`, `track_id`, `job_id`, `old_source_id`, `file_path`, `sha256` (+7) |
<!-- auto:end:db_schema -->
