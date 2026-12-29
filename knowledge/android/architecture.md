---
verified_at: 2026-12-29 (android 3869868 · main · v0.2.1 / versionCode 43)
owns: kwhale-android/build.gradle.kts, kwhale-android/settings.gradle.kts, kwhale-android/gradle/libs.versions.toml, kwhale-android/compose_compiler_config.conf, kwhale-android/core/model/**, kwhale-android/app/src/main/java/org/dueattendant149/kwhale/{KwhaleApp,MainActivity,AuthActivity,SettingsStore}.kt
breaks_if: меняется структура Gradle-модулей, стек версий или точка входа KwhaleApp
layer: public
doc_type: spec
---

# Android Client (`v0.2.x`) — Архитектура и Модули (`kwhale-android/`)

Документация описывает актуальную ветку **`main`** (релизы **`v0.2.0` / `v0.2.1`**, `versionCode 43`, после слияния `refactor/m3-compose-widget-rust`). До-0.1.32 XML/legacy виджеты и RE-артефакты полностью устарели и выведены из индекса.  
Автогенерируемая карта всех файлов, экранов и тестов: [`../maps/android-modules.md`](../maps/android-modules.md).

## 1. Технологический стек (`gradle/libs.versions.toml`)

- **Kotlin** `2.1.0` · **AGP** `8.7.3` · **Coroutines** `1.9.0` · **kotlinx.serialization** `1.7.3`
- **UI:** Jetpack Compose BOM `2025.05.01` + **Material 3 Expressive** (`material3:1.4.0-alpha17`) + Navigation Compose `2.8.5` + Coil `2.7.0`
- **Аудио:** AndroidX **Media3** `1.7.1` (ExoPlayer + MediaSession)
- **Виджет:** AndroidX **Glance** `1.2.0` (`SizeMode.Exact`, pure Material You)
- **Сеть / Хранение / Фон:** **OkHttp** `4.12.0` (напрямую, **без Retrofit**!) · DataStore `1.1.1` · WorkManager `2.10.0`

## 2. Граф 5 Gradle-модулей (`settings.gradle.kts`)

```
:app (Activity, Media3Player/PlaybackService, Data/Downloads, Screens/Sheets, Glance Widget, AppUpdater)
 ├── :core:model    (чистые доменные модели: Track, ArtistCredit, Album, Artist, Playlist, Visibility)
 ├── :core:network  (OkHttp ApiClient, KwhaleApi, HostPolicy/AuthInterceptor, Keystore AES-GCM TokenStore, wire DTO)
 ├── :core:player   (чистая логика очереди и состояния без Android SDK: PlaybackState, QueuePlanner)
 └── :core:design   (MaterialExpressiveTheme, KwhaleAccentCatalog, KwhaleDesign, KwhaleExpressive)
```

> **Почему это важно при поиске багов:** логика сети (`:core:network`), планирования очереди (`:core:player`) и контраста темы (`:core:design`) вынесены в чистые JVM-модули с мгновенными юнит-тестами (`./gradlew :core:network:test`).

## 3. Точки входа приложения (`:app`)

| Файл | Назначение |
|---|---|
| `KwhaleApp.kt` | Корневой DI/singleton контейнер: ленивая/асинхронная инициализация `KwhaleApi`, `EncryptedTokenStore`, `LibraryRepository`, `TrackReactionStore`, `ReplacedTrackStore`, `PlaybackCache`, `Media3Player`, `EventTracker`, `WidgetStatePublisher` |
| `MainActivity.kt` | Основной хост Jetpack Compose (`KwhaleRoot`), обработка deep-link `/share/s/{id}` и виджет-интентов |
| `AuthActivity.kt` | Экран входа / регистрации (выбор URL сервера через `ServerUrl`, invite-only регистрация, логин) |
| `SettingsStore.kt` | Локальные настройки пользователя (URL сервера, тема/акцент, качество стриминга/загрузки `opus96`/`opus160`/`original`) |
| `compose_compiler_config.conf` | Конфигурация стабильности типов для Compose Compiler (убирает лишние рекомпозиции доменных/сетевых моделей) |
| `util/Coroutines.kt` | Общие cancellation-safe утилиты корутин (не глотать `CancellationException`!) |

## 4. Связь с другими карточками Android

- Сеть, токены, single-origin, Rust-контракт → [`network-auth.md`](network-auth.md)
- Media3, кеш, офлайн-загрузки, `replacedTracks` → [`player-cache-offline.md`](player-cache-offline.md)
- M3 Expressive UI, `PlayerScreen`, Glance-виджет → [`ui-m3-widget.md`](ui-m3-widget.md)
- Тесты, `AppUpdater`, релизная подпись APK → [`testing-release.md`](testing-release.md)
