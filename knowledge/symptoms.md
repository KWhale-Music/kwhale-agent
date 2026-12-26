---
verified_at: 2026-12-26 (server 85e7477 · android d7fd983)
owns: agent/knowledge/symptoms.md
breaks_if: переименовываются ключевые файлы/символы, упомянутые в таблице симптомов
layer: public
doc_type: playbook
---

# Таблица маршрутизации «Симптом → Код, Символ, Тест»

Быстрый справочник для локальной модели: позволяет выйти на корневой файл и тест за **1 шаг** без слепого поиска по всему репозиторию.

## 1. Rust Backend (`kwhale-v3/server-rs/`)

| Симптом / класс бага | Где искать (файл + символ) | Что проверить / инвариант | Быстрый тест |
|---|---|---|---|
| 401 при refresh, двойная ротация или неверный пароль | `kwhale-api/src/routes/auth.rs` (`refresh`, `login`) · `kwhale-core/src/auth.rs` (`verify_password`, `hash_token`) | Refresh token хешируется SHA-256 и отзывается при использовании; scrypt rehash | `cargo test -p kwhale-core auth` |
| Стрим возвращает 200 вместо 206, битый Range или неверный MIME | `kwhale-api/src/routes/stream.rs` (`get_stream`, `get_stream_quality`) · `kwhale-media/src/stream.rs` (`parse_single_range`, `mime_for_path`) | `parse_single_range` границы включительные; `X-Audio-Representation` для opus | `cargo test -p kwhale-media stream` |
| Транскод Opus96/160 не стартует или кэш не инвалидируется | `kwhale-media/src/transcode.rs` (`TranscodeManager`, `normalize_quality`) | `TRANSCODE_VERSION`, путь кэша по `track_id` | `cargo test -p kwhale-media transcode` |
| Дубликаты треков/артистов или потерянные `feat.` | `kwhale-core/src/{dedup,identity,normalize}.rs` · `kwhale-media/src/upsert.rs` (`synthesize_canonical_metadata`, `expand_artists_non_shrinking`) | `expand_artists_non_shrinking` не сужает список артистов; `DURATION_TOLERANCE_SEC` | `cargo test -p kwhale-core` |
| Поиск плохо ранжирует совпадения или не ждёт внешние источники | `kwhale-core/src/search_rank.rs` (`track_score`) · `kwhale-api/src/search_service.rs` (`search_remote`) · `kwhale-api/src/routes/search.rs` | `?wait=true`, TTL `search_cache`, `SOURCE_PROXY_*` | `cargo test -p kwhale-core search_rank` |
| GC удалил нужный трек или не чистит сирот | `kwhale-media/src/gc.rs` (`run_gc`) | Пины: `favorites`, `playlist_tracks`, скачанные/заменяемые треки | `cargo test -p kwhale-media --test q9_and_gc_integration` |
| Фейковый FLAC (апскейл из MP3) прошёл как lossless | `kwhale-media/src/lossless.rs` (`CUTOFF_MIN_HZ`, `CUTOFF_DROP_DB`) · `kwhale-media/src/quality.rs` | Спектральный cutoff PSD-анализ | `cargo test -p kwhale-media lossless` |
| Закачка зависла / retry не срабатывает / пропал файл на диске | `kwhale-media/src/downloader.rs` (`run_worker`, `reconcile_missing`, `MAX_ATTEMPTS`) | Очередь `download_jobs`, статусы и `attempts` | `cargo test -p kwhale-media downloader` |
| Обложка 404, битый ресайз или ETag не совпадает | `kwhale-api/src/routes/images.rs` (`get_image`, `etag_matches`) · `kwhale-media/src/images.rs` (`encode_rgb_webp`) | `PLACEHOLDER_ID`, валидные `size` (`sm`/`md`/`lg`) | `cargo test -p kwhale-media images` |
| Миксы/рекомендации пустые, падает скоринг или `prompt_mix` | `kwhale-rec/src/{mixes,candidates,scoring,profile,llm,sequencer}.rs` · `kwhale-api/src/routes/recommendations.rs` | `mv_user_track_stats`, `scoring_profiles`, LLM fallback `plan_from_prompt_fallback` | `cargo test -p kwhale-rec --lib` |
| Индексатор не проставляет BPM/energy или застрял `index_jobs` | `kwhale-rec/src/indexer.rs` (`reset_stale_running`, `drain_tags`) · `server-rs/dsp/kwhale_dsp.py` (`_claim_dsp`, `extract_dsp`) | DSP идёт через отдельный Python-воркер Essentia | `cargo test -p kwhale-rec indexer` |
| Replacement v3 не забирает джобы днём или пропускает не ту версию | `kwhale-replacement/src/{worker,night,engine_v3,verifier,selection}.rs` | `is_night_window` при `REPLACEMENT_NIGHT_ENABLED=true`; `GIGAAM_MIN_BG_COS` / `GIGAAM_MIN_BASS_CORR` | `cargo test -p kwhale-replacement --lib` |
| Утечка VRAM или креш GigaAM | `kwhale-replacement/src/gigaam_ffi.rs` (`run_encode_manifest`) · `kwhale-server/src/main.rs` (`Role::GigaamEncode`) | Должен запускаться в дочернем процессе `kwhale-server gigaam-encode` | `cargo test -p kwhale-replacement gigaam` |
| Soulseek (`slskd`) залип, 403 на `/server` или голодает поиск | `kwhale-replacement/src/{connectors_v3,soulseek_client}.rs` | Раздельные очереди `dl_queues`, `reconcile_transfers`, heal timers | `cargo test -p kwhale-replacement` |
| Ошибка миграции БД или `schema.sql` не подтянулся в Docker | `kwhale-db/src/schema.rs` (`apply_schema`, `SCHEMA_SQL`) · `kwhale-v3/server/app/schema.sql` | `include_str!("../../../../server/app/schema.sql")` требует Docker context = корень репо | `cargo test -p kwhale-db` |
| Коннектор не видит прокси или падает по rate-limit | `kwhale-connectors/src/httpcore.rs` (`proxy_for`, `throttle`) · Layer 2 `CONNECTORS_LOCAL.md` | Приоритет: `SOURCE_PROXY_<NAME>` → `SOURCE_PROXY_DEFAULT` → `VPN_PROXY` | `cargo test -p kwhale-connectors` |
| Битая OG-карточка `/share/card` или CSP блокирует `/share/embed` | `kwhale-api/src/{share_service,embed_service}.rs` · `kwhale-media/src/share_card.rs` | `frame_ancestors_csp`, `normalize_allowed_origins`, `ShareRecord::is_expired` | `cargo test -p kwhale-api` |

## 2. Android Client `0.1.32+` (`kwhale-android/`)

| Симптом / класс бага | Где искать (файл + символ) | Что проверить / инвариант | Быстрый тест |
|---|---|---|---|
| Пользователя разлогинивает при плохом интернете / гонка 401 | `core/network/.../Interceptors.kt` (`AuthInterceptor`) · `ApiClient.kt` (`refreshSession`) | Сериализованный refresh lock; сетевой `IOException` не чистит `TokenStore` | `./gradlew :core:network:test --tests "*AuthInterceptorTest*"` |
| Запрос ушёл на внешний хост или неверный URL сервера | `core/network/.../Interceptors.kt` (`HostPolicyInterceptor`) · `ServerUrl.kt` | Single-origin policy: только разрешённый origin | `./gradlew :core:network:test --tests "*ServerUrlTest*"` |
| Падение шифрования токенов / сброс сессии после перезапуска | `core/network/.../TokenStore.kt` (`AndroidKeystoreSessionCipher`, `EncryptedTokenStore`) | Keystore AES-GCM, fallback на повреждённый ciphertext | `./gradlew :core:network:test --tests "*TokenStoreTest*"` |
| Десериализация JSON падает против Rust-бэкенда | `core/network/.../model/*.kt` · `KwhaleApi.kt` | Совместимость полей с `kwhale-api/src/dto.rs` | `./gradlew :core:network:test --tests "*RustContractTest*"` |
| После замены трека на сервере играет старый кэш / старый офлайн | `app/.../data/ReplacedTrackStore.kt` · `player/PlaybackCache.kt` · `data/LibraryRepository.kt` | `evictTrack` + `X-Bypass-Edge: 1` на 14 дней + `replaceExisting` | `./gradlew :app:testDebugUnitTest --tests "*ReplacedTrackStoreTest*"` |
| Очередь плеера прыгает, теряет трек или ломает shuffle/repeat | `core/player/.../QueuePlanner.kt` · `app/.../player/Media3Player.kt` · `PlaybackService.kt` | Стабильные `QueueEntry`, `QueuePatch`, Media3 wake lock | `./gradlew :core:player:test` |
| Скачивание в офлайн падает или сохраняет обрезанный файл | `app/.../download/{TrackDownloader,DownloadQueueStore,DownloadWorker,BatchDownloadWorker}.kt` | Ключ по `trackId` (не URL), проверка `DurationMismatchException` | `./gradlew :app:testDebugUnitTest --tests "*LibraryAndDownloadTest*"` |
| Виджет плеера обрезается, не обновляет кнопки или не реагирует на тап | `app/.../widget/{PlayerWidget,WidgetLogic,WidgetStatePublisher,WidgetActions,PlayerSnapshotStore}.kt` | Glance 1.2 `SizeMode.Exact`, pure Material You, `widgetLayoutSpec(w, h)` | `./gradlew :app:testDebugUnitTest --tests "*WidgetLogicTest*"` |
| Краш `IllegalArgumentException: Key already used` в списке | `app/.../ui/components/LazyKeys.kt` · экраны `ui/screens/*.kt` | Все `LazyColumn`/`LazyRow` ключи строятся через `LazyKeys` | `./gradlew :app:testDebugUnitTest --tests "*LazyKeysTest*"` |
| Плохой контраст акцента, мигание фона плеера или тормоза blur | `core/design/.../KwhaleTheme.kt` · `app/.../ui/player/{PlayerPalette,FastStackBlurTransformation,PlayerControls}.kt` | WCAG контраст, downsampled blur, отсутствие 4Hz рекомпозиций | `./gradlew :core:design:test :app:testDebugUnitTest --tests "*PlayerPaletteTest*"` |
| Не работает in-app обновление APK | `app/.../update/AppUpdater.kt` · `ui/components/AppUpdateDialog.kt` | Сравнение `versionCode`, скачивание `/v1/app-release/apk`, единая release-подпись | `./gradlew :app:testDebugUnitTest --tests "*AppUpdaterTest*"` |

## 3. Зафиксированные агентами симптомы (append via `kwhale-dev append --kind symptom`)
