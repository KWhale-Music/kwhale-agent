---
verified_at: 2026-12-26 (server 85e7477 · android d7fd983)
owns: kwhale-android/api/openapi.yaml, kwhale-v3/server-rs/crates/kwhale-api/src/{dto,error,middleware}.rs
breaks_if: меняются wire-конвенции /v1, схема ошибок RFC 7807, заголовки стриминга или структура /share и /embed
layer: public
doc_type: contract
---

# Контракт API — KWhale Core v1 (`/v1`), `/admin/api`, `/share`, `/share/embed`

Единая спецификация wire-протокола: `kwhale-android/api/openapi.yaml` (65 paths).  
Полная автогенерируемая таблица всех 150+ роутов (Axum ↔ OpenAPI ↔ `KwhaleApi.kt`): [`maps/api-routes.md`](maps/api-routes.md).

## 1. Общие правила wire-протокола (`/v1`)

- **Базовый префикс:** строго `/v1` (старый `/api/v1` не существует).
- **Формат JSON:** `camelCase`, все сущностные ID — **строки** (`"42"`), пагинация курсорная `{ "items": [...], "nextCursor": "..." | null }`.
- **Ошибки:** RFC 7807 `application/problem+json` (`type`, `title`, `status`, `detail`, опционально `code`, `retryAfter`). Реализация: `kwhale-api/src/error.rs` (`ApiError`), клиентский парсер: `kwhale-android/core/network/.../ApiException.kt`.
- **Идемпотентность:** мутирующие операции поддерживают `Idempotency-Key` (таблица `idempotency_keys`, `extractors.rs::header_idempotency_key`).
- **Один origin:** обложки приходят как `ImageRef` (`/v1/images/{imageId}?size=sm|md|lg`), аудио — через `/v1/tracks/{trackId}/stream` или `/v1/tracks/{trackId}/stream/{quality}`. Внешних URL/редиректов в JSON нет.

## 2. Аутентификация и медиа-токены

- **Access token:** JWT (`Authorization: Bearer <token>`, TTL `JWT_ACCESS_MINUTES`).
- **Refresh token:** opaque token, хранится в БД как SHA-256 хеш (`refresh_tokens`), **ротируется при каждом `/v1/auth/refresh`** (`routes/auth.rs::refresh`).
- **Media auth (`routes/stream.rs::MediaAuth`):** стриминг принимает либо `Authorization: Bearer`, либо query `?token=<signed_stream_token>` из `GET /v1/tracks/{trackId}/stream-link?compat=0|1` (используется Discord/Lavalink, embed и плеерами).
- **Регистрация:** invite-only (`POST /v1/auth/register` с кодом из `invites`), хеширование паролей — `scrypt` (`kwhale-core/src/auth.rs`).

## 3. Стриминг, качества и `replacedTracks`

- `GET/HEAD /v1/tracks/{trackId}/stream` — оригинальный файл с диска (или прокси-стрим / stream cache).
- `GET/HEAD /v1/tracks/{trackId}/stream/{quality}` — path-разделённые профили транскода (`opus96`, `opus160`, `original` — `kwhale-media/src/transcode.rs`).
  - Обязательные заголовки ответа: `Accept-Ranges: bytes`, `Content-Range` (при `206 Partial Content`), `X-Audio-Representation`, `ETag`.
  - Если клиент шлёт `X-Bypass-Edge: 1`, прокси/Edge должен пропустить кеш и сходить на origin за свежим файлом.
- **`GET /v1/library/revision`** возвращает `revision` и список `replacedTracks: [{ trackId, replacedAt, reason }]`. Клиент при обнаружении записи эвиктит локальный кеш трека, перекачивает офлайн-копию и выставляет `X-Bypass-Edge: 1` на 14 дней (`ReplacedTrackStore.kt`).

## 4. Группы роутов

| Префикс | Назначение | Аутентификация | Реализация в Rust |
|---|---|---|---|
| `/v1/auth/*`, `/v1/me*` | Регистрация, логин, ротация refresh, профиль | Public / Bearer | `routes/auth.rs` |
| `/v1/search*` | Агрегированный поиск (`?wait=true`, `mode`), подсказки, история | Bearer | `routes/search.rs`, `search_service.rs` |
| `/v1/tracks/*`, `/albums/*`, `/artists/*` | Каталог, лайки/дизлайки, цензура, лирика, `stream-link`, `info` | Bearer | `routes/catalog.rs`, `routes/stream.rs` |
| `/v1/playlists/*`, `/v1/library/*`, `/v1/home`, `/v1/history`, `/v1/events` | Библиотека, реордер, ревизия, события | Bearer | `routes/playlists.rs`, `routes/library.rs` |
| `/v1/recommendations/*`, `/v1/mixes/*`, `/v1/scoring/*` | Персональные миксы, prompt-mix, онбординг, профили скоринга | Bearer | `routes/recommendations.rs` |
| `/v1/uploads/*` | Загрузка своих аудиофайлов и обогащение метаданных | Bearer | `routes/uploads.rs` |
| `/v1/images/{imageId}` | Кеш обложек (`sm`/`md`/`lg`, WebP/PNG, `ETag`) | Public / Bearer | `routes/images.rs` |
| `/v1/share*`, `/v1/app-release/*`, `/v1/health`, `/v1/config` | Создание share-ссылок, in-app апдейтер, конфиг | Bearer / Public | `routes/share.rs`, `routes/releases.rs`, `routes/health.rs` |
| `/admin`, `/admin/api/*` | WebUI админки, коннекторы, юзеры, инвайты, quality/replacement/soulseek, embeds | Bearer (`role=admin`) | `routes/admin.rs`, `routes/admin_stage1.rs` |
| `/share/*`, `/share/embed/*` | Публичные страницы шеринга, OG-карточки, встраиваемые виджеты (CSP `frame-ancestors`) | Public / Widget token | `routes/share.rs`, `routes/embed.rs` |

## 5. Проверка дрейфа контракта

- Сквозная трассировка любого эндпоинта: `kwhale-dev trace <path_or_keyword>`
- Проверка Android-моделей против Rust JSON: `cd kwhale-android && ./gradlew :core:network:test --tests "*RustContractTest*" --max-workers=2`
- Автообновление таблицы роутов: `kwhale-dev rebuild-maps`
