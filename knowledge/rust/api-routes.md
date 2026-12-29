---
verified_at: 2026-12-29 (server ad37457 v3.0.0-beta.1)
owns: kwhale-v3/server-rs/crates/kwhale-api/**
breaks_if: меняются роутеры Axum, extractors, middleware, DTO, сериализация треков или share/embed сервисы
layer: public
doc_type: spec
---

# Rust Backend — HTTP API, Роутеры, Share & Embed (`kwhale-api`)

Крейт `kwhale-v3/server-rs/crates/kwhale-api/` (~14.8k LOC) реализует весь HTTP-слой на **Axum 0.8**.  
Полная таблица всех роутов: [`../maps/api-routes.md`](../maps/api-routes.md). Быстрая трассировка: `kwhale-dev trace <path>`.

## 1. Ключевые модули ядра `kwhale-api/src/`

| Файл | Назначение и главные символы |
|---|---|
| `lib.rs` | Сборка роутеров `build_router(state)` (вложенные `v1`, `admin_api`, `share_public`, `embed_public`), `health_router()`, `serve()` |
| `state.rs` | `AppState` (пул `PgPool`, `Settings`, `ConnectorRegistry`, `HttpCore`, `RecEngine`, `TranscodeManager`, LRU-кеш юзеров `get_cached_user`/`invalidate_user_cache`) |
| `extractors.rs` | `AuthUser`, `AdminUser`, `parse_id`, `page_params`/`make_cursor`, `extract_client_ip`, `header_idempotency_key`, `idempotent_get` |
| `error.rs` | `ApiError` → RFC 7807 `application/problem+json` (`not_found`, `bad_request`, `unauthorized`, `forbidden`, `conflict`) |
| `middleware.rs` | `response_headers_middleware`, `build_cors_layer` |
| `dto.rs` | Все wire-структуры JSON (`camelCase`, строковые ID, `ImageRef::from_id` / `placeholder`, `AuthResponse`, `User`) |
| `serializers.rs` | Преобразование строк БД в DTO: `build_track_dtos`, `track_dto`, `cluster_ids_for_track`, `ensure_entities_for_track` |
| `search_service.rs` | `SearchService`: локальный поиск (`search_local_*_ids`) + параллельный опрос подключённых коннекторов (`search_remote`) с `watch`-channel **singleflight** (`WAIT_ALL_TIMEOUT=6000ms`) + кеш `search_cache` |
| `share_service.rs` | `ShareRecord`, TTL 7д (`is_expired`), кросс-платформенные ссылки (`PLATFORM_ORDER`, `connector_to_platform`) |
| `embed_service.rs` | `EmbedWidgetRecord`, `normalize_allowed_origins`, `frame_ancestors_csp`, `schedule_widget_warm` |
| `assets.rs` | Встроенные через `rust-embed` / override (`WEBUI_DIR`) ассеты `/admin`, `/share`, логотипы и SVG платформ |

## 2. Модули роутов `kwhale-api/src/routes/`

| Файл | Зона ответственности |
|---|---|
| `auth.rs` | `register` (invite-only), `login`, `refresh` (ротация!), `logout`, `get_me`, `patch_me`, `change_my_password`, `ensure_seed_user` |
| `search.rs` | `/v1/search` (`?wait=true`, `mode`, `type`), `/v1/search/suggestions`, `/v1/search/history` |
| `catalog.rs` | `/v1/tracks/{id}` (детали, `/info`, `/stream-link`, `/lyrics`, `/like`, `/dislike`, `/censorship`), `/v1/albums/*`, `/v1/artists/*` (+ `/sync`) |
| `stream.rs` | `MediaAuth` (Bearer или `?token=`), `get_stream`, `head_stream`, `get_stream_quality` (`opus96`/`opus160`/`original`, HTTP `206 Range`) |
| `library.rs` | `/v1/home`, `/v1/library/tracks` (+ reorder), `/v1/library/revision` (включая `replacedTracks`!), `/library/albums|artists|playlists`, `/v1/history`, `/v1/events` |
| `playlists.rs` | CRUD плейлистов, `add`/`remove`/`reorder` треков (`renumber_playlist`), обложки, follow, bulk like |
| `recommendations.rs` | `/v1/recommendations/*` (`top-artists`, `genres`, `onboarding`, `shuffle`), `/v1/mixes/*` (`prompt_mix`), `/v1/tracks/{id}/similar`, `/v1/scoring/profiles/{label}` |
| `uploads.rs` | `upload_track` (multipart), `list_enrichments`, `confirm_enrichment`, `reject_enrichment` |
| `images.rs` | `/v1/images/{imageId}?size=` + `ETag` (`normalize_etag`, `etag_matches`, `304 Not Modified`) |
| `share.rs` | `/v1/share*` (создание) + публичные `/share/`, `/share/s/{id}`, `/share/card/{file}`, `/share/cover/{id}`, `/share/go/{id}/{platform}` |
| `embed.rs` | `/share/embed/{widget_id}`, `/stream/{track_id}`, `/open` + `/admin/api/embeds/*` |
| `releases.rs` | `/v1/app-release/latest` и `/v1/app-release/apk` (in-app апдейтер Android) |
| `admin.rs` + `admin_stage1.rs` | `/admin` WebUI + `/admin/api/*`: коннекторы (`connect`/`check`/`disconnect`), прокси, юзеры/инвайты, quality scan/reconcile/delete, censorship, replacement jobs, `soulseek/heal` |
| `health.rs` | `/healthz`, `/v1/health`, `/v1/config` |

## 3. Частые ловушки при правке `kwhale-api`

- **Кеш пользователя в `AppState`:** после смены роли, пароля или удаления юзера обязательно вызывайте `state.invalidate_user_cache(user_id)`.
- **Сериализация `ImageRef`:** никогда не возвращайте raw `http(s)://...` из внешних источников; используйте `ImageRef::from_id(...)` (`/v1/images/{id}`).
- **Стриминг `MediaAuth`:** Android плеер шлёт `Authorization: Bearer`, а Discord/Lavalink и браузерный `<audio>` — query `?token=`. Не ломайте `MediaAuth::from_request_parts` в `routes/stream.rs`.
- **Idempotency & Pagination:** курсоры кодируются через `extractors.rs::make_cursor` / `page_params`; не меняйте формат курсора вразрез с клиентами.
- **Админ-роуты:** проверяйте, что каждый новый `/admin/api/*` роут использует экстрактор `AdminUser`, а не `AuthUser`.
