---
verified_at: 2026-12-26 (server 85e7477)
owns: kwhale-v3/server-rs/crates/kwhale-rec/**, kwhale-v3/server-rs/dsp/**
breaks_if: меняются стадии index_jobs, Essentia DSP sidecar, скоринг миксов, LLM prompt_mix или weekly_releases
layer: public
doc_type: spec
---

# Rust Backend — Рекомендации, Индексатор и DSP Sidecar (`kwhale-rec` + `dsp`)

Рекомендательный движок работает целиком на PostgreSQL + `pgvector` без внешних очередей. Индексация аудио-фич вынесена в отдельный легковесный Python-sidecar с Essentia (`ADR 003`).

## 1. Конвейер индексации (`index_jobs`)

Стадии определяются в `kwhale-rec/src/queue.rs` (`DEFAULT_KINDS`, `enqueue_track`, `model_version_for`):

1. **`dsp` (`server-rs/dsp/kwhale_dsp.py`)** — отдельный контейнер/воркер:
   - Забирает задачи `_claim_dsp`, декодирует аудио через `ffmpeg`/Essentia (`extract_dsp`), сохраняет BPM, energy, danceability, valence, loudness и встроенную лирику (`_extract_embedded_lyrics`) в `track_features`, обновляет heartbeat (`service_status`) и перепоставляет downstream-стадии (`_requeue_downstream`).
2. **`tags` (`kwhale-rec/src/tagger.rs` + `indexer.rs::drain_tags`)** — нормализация жанров, определение языка (`detect_language`), эпохи (`era_from_year`), тегирование (с circuit breaker для опционального LLM `DEEPSEEK_*`).
3. **`audio` (`kwhale-rec/src/audio_embed.rs` + `indexer.rs::drain_audio`)** — z-score аудио-вектор (`embed_dsp_zscore`, `EMBED_DIM`) поверх `track_features` и `rec_feature_stats` → `track_emb_audio`.
4. **`text` (`kwhale-rec/src/indexer.rs::drain_text`)** — текстовые эмбеддинги (название + артисты + теги + полная лирика без обрезки) через OpenAI-совместимый эндпоинт `GIGA_EMBEDDINGS_URL` → `track_emb_text`.

При перезапуске воркера `indexer.rs::reset_stale_running` возвращает зависшие задачи обратно в очередь.

## 2. Генерация миксов и скоринг (`kwhale-rec/src/`)

| Файл | Роль и ключевые символы |
|---|---|
| `profile.rs` | `UserProfile`, `UserContext`, `TasteVectors`, `load_genre_affinity`, `load_seed_ids`, `load_taste_vectors` |
| `candidates.rs` | `collect`, `collect_for_request`, `cooc_neighbours_with_weight`, `audio_neighbours`, `text_neighbours_with_sim`, `same_artist_or_genre`, `within_days` |
| `scoring.rs` | `Candidate`, `Scored`, `PRESET_WEIGHTS`, `seed_profiles`, `octave_bpm_diff` (учёт двойного/половинного BPM!), `candidate_families`, `candidate_artists` |
| `sequencer.rs` | `sequence_playlist`, `sequence_discovery` — разнообразие по артистам, плавные переходы |
| `mixes.rs` | `RecEngine`, `MOOD_TITLES`, `list_mixes`, `build`, кеширование (`clear_cache`) |
| `llm.rs` | `QueryPlan`, `plan_for_mood`, `preset_for_prompt`, `plan_from_prompt_fallback` (детерминированный fallback для `POST /v1/mixes/prompt`, если LLM недоступен или выключен) |
| `stats.rs` | `refresh_stats`, `refresh_mood_profiles`, `calibrate_scoring_profiles` (пересчёт materialized views `mv_user_track_stats`, `mv_user_artist_stats`, `mv_item_cooccurrence`) |
| `weekly_releases.rs` | `run()` — автоплейлисты новых релизов (`playlists.source='recommendation'`, `is_system=true`, таблица `weekly_release_playlists`) |
| `eval_rec.rs` | Офлайн-метрики (`hit_rate`, `mean_percentile`, `jaccard`, `event_metrics`, `prompt_relevance`, `holdout`, `benchmark_suite`) — запуск через `kwhale-server eval-rec` |

## 3. Типовые ловушки

- **Смена колонок в `mv_user_track_stats` / `mv_user_artist_stats`:** требует обновления `DROP_STALE_MV_V1_DDL` в `kwhale-db/src/schema.rs`, иначе на старой БД останутся старые MV.
- **Нет DSP-фич у новых треков:** проверьте, что sidecar `dsp` (`kwhale_dsp.py`) запущен и пишет heartbeat в `service_status`, а не ищите Essentia внутри Rust-бинаря.
- **Системные автоплейлисты:** обязаны иметь `source = 'recommendation'` и `is_system = true`, чтобы клиент показывал их в библиотеке по общему плейлист-контракту без прав на удаление.

## 4. Тестирование

```bash
cd kwhale-v3/server-rs
CARGO_BUILD_JOBS=4 cargo test -p kwhale-rec --lib
```
