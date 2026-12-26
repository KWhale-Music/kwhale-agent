---
verified_at: 2026-12-26 (android d7fd983)
owns: kwhale-android/core/player/**, kwhale-android/app/src/main/java/org/dueattendant149/kwhale/{player,data,download,analytics}/**
breaks_if: меняются Media3Player, PlaybackService, QueuePlanner, PlaybackCache, ReplacedTrackStore или WorkManager downloads
layer: public
doc_type: spec
---

# Android (`0.1.32+`) — Media3 Плеер, Кеш, Офлайн и `replacedTracks`

Слой воспроизведения, локальных данных и фоновой загрузки разбит на чистый `:core:player` (без Android-зависимостей) и реализацию в `:app` поверх **Media3 1.7.1** и **WorkManager 2.10**.

## 1. Воспроизведение (`:core:player` + `:app/player/`)

| Файл | Ответственность |
|---|---|
| `core/player/.../QueuePlanner.kt` | Чистое планирование очереди (`QueueEntry`, `QueuePatch`): вставка, перестановка, shuffle/unshuffle, удаление без скачков текущего трека |
| `core/player/.../PlaybackState.kt` | Иммутабельный снимок состояния (`PlaybackState`, `PlaybackPosition`, `RepeatMode`) |
| `app/.../player/Media3Player.kt` | Обёртка над ExoPlayer/MediaController (~1.2k LOC): связывает `QueuePlanner`, выбор источника (офлайн файл → `PlaybackCache` → `/v1/tracks/{id}/stream/{quality}`), восстановление очереди, публикацию в `WidgetStatePublisher` и `EventTracker` |
| `app/.../player/PlaybackService.kt` | Foreground `MediaSessionService` (Media3 `1.7.1`): уведомление, системные медиа-кнопки, Media3 wake lock |
| `app/.../player/PlaybackCache.kt` | Локальный дисковый кеш ExoPlayer (`SimpleCache`) с явным `evictTrack(trackId)` для инвалидации при замене файла |
| `app/.../player/AuthHttpDataSourceFactory.kt` | DataSource с актуальным `Bearer`-токеном и автоподстановкой заголовка **`X-Bypass-Edge: 1`** для треков из `ReplacedTrackStore` |
| `app/.../player/SchemeRoutingDataSource.kt` | Маршрутизация между локальным файлом (`file://` из `DownloadStore`) и HTTP-стримом |
| `app/.../player/QueuePrefetcher.kt` | Прогрев следующих треков очереди в `PlaybackCache` |

## 2. Данные, кеш библиотеки и `replacedTracks` (`:app/data/`)

| Файл | Ответственность |
|---|---|
| `LibraryRepository.kt` | Синхронизация библиотеки, плейлистов, альбомов, ревизии `/v1/library/revision`, обработка `replacedTracks` (эвикция `PlaybackCache` + тихая перекачка офлайн-копии с `replaceExisting = true`) |
| `ReplacedTrackStore.kt` | Хранит `trackId → expiresAt` на **14 дней** после получения `replacedTracks`, чтобы стриминг и перекачка шли с `X-Bypass-Edge: 1` в обход старого Edge-кеша |
| `TrackReactionStore.kt` | Оптимистичное локальное состояние лайков/дизлайков/жалоб на цензуру (`reportCensorship`) с синхронизацией |
| `ContentCache.kt` + `CacheSnapshots.kt` | Кеш экранов Home/Library/Collection с защитой от гонки смены аккаунта/scope (коммит `283f24f`) |
| `RemoteMappers.kt` | Конвертация wire DTO (`:core:network`) ↔ доменные модели (`:core:model`) |
| `TrackUploadHelper.kt` | Загрузка пользовательских аудиофайлов (`POST /v1/uploads/tracks`) |

## 3. Офлайн-загрузки и аналитика (`:app/download/` + `:app/analytics/`)

- **Инвариант ключа (`DownloadStore.kt`):** скачанные треки индексируются строго по стабильному **`trackId`**, никогда по URL стрима.
- **`TrackDownloader.kt`:** скачивает во временный файл, проверяет длительность (при несовпадении бросает `DurationMismatchException` и не подменяет нормальный трек 30-секундным превью), затем атомарно переносит.
- **`DownloadQueueStore.kt` + `DownloadWorker.kt` + `BatchDownloadWorker.kt` + `DownloadObserver.kt`:** очередь WorkManager со статусами `NotDownloaded | Queued | Downloading | Downloaded | Failed`.
- **`analytics/EventTracker.kt`:** батчинг и дедупликация событий (`play`, `pause`, `skip`, `complete`) в `POST /v1/events` для рекомендательного движка.

## 4. Типовые ловушки

- **Смена аккаунта или сервера:** обязательно сбрасывать scope `ContentCache` и очищать `ReplacedTrackStore` / `PlaybackCache` при необходимости, чтобы не было гонки старых снапшотов.
- **Тихая перекачка при `replacedTracks`:** должна проходить с `replaceExisting = true` и `X-Bypass-Edge: 1`, иначе Edge вернёт старую цензурированную/низкокачественную копию.
- **Таймер/прогресс воспроизведения:** не запускать 4Hz polling прямо в корневой Compose-стейт (это вызывало recomposition storm — исправлено в `7071a92`).

## 5. Тестирование

```bash
cd kwhale-android
./gradlew :core:player:test :app:testDebugUnitTest --tests "*ReplacedTrackStoreTest*" --tests "*LibraryRepositoryTest*" --tests "*TrackReactionStoreTest*" --tests "*LibraryAndDownloadTest*" --max-workers=2
```
