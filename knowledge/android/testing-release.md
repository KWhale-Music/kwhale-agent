---
verified_at: 2026-12-29 (android 3869868 · v0.2.1)
owns: kwhale-android/app/src/main/java/org/dueattendant149/kwhale/update/**, kwhale-android/app/src/test/**, kwhale-android/core/*/src/test/**
breaks_if: меняются команды Gradle-тестов, механизм AppUpdater или правила release-подписи APK
layer: public
doc_type: runbook
---

# Android (`0.1.32+`) — Тестирование, Сборка, In-App Обновления и Подпись

## 1. Команды локальной проверки и сборки

> Всегда ограничивайте параллелизм Gradle (`--max-workers=2`) на десктопах с ограниченной RAM/NVMe.

```bash
cd kwhale-android

# Все юнит-тесты всех 5 модулей
./gradlew testDebugUnitTest :core:network:test :core:player:test :core:design:test --max-workers=2

# Таргетный запуск одного тестового класса (быстро при поиске бага)
./gradlew :core:network:test --tests "*RustContractTest*" --max-workers=2
./gradlew :app:testDebugUnitTest --tests "*WidgetLogicTest*" --max-workers=2

# Проверка компиляции Debug APK
./gradlew :app:assembleDebug --max-workers=2
```

## 2. Карта юнит-тестов (20 файлов)

| Модуль | Тест-файлы | Что проверяют |
|---|---|---|
| `:core:network` | `ApiClientSessionRaceTest`, `AuthInterceptorTest`, `KwhaleApiTest`, `RustContractTest`, `ServerUrlTest`, `TokenStoreTest` | Гонки refresh-lock, single-origin, Keystore AES-GCM, парсинг JSON `server-rs` |
| `:core:player` | `QueuePlannerTest` | Перестановка, shuffle/unshuffle, удаление без потери позиции |
| `:core:design` | `KwhaleThemeContrastTest` | WCAG-контрастность всех акцентных тем |
| `:app` | `LibraryAndDownloadTest`, `EventTrackerTest`, `LibraryRepositoryTest`, `ReplacedTrackStoreTest`, `TrackReactionStoreTest`, `PlaybackStateTest`, `QueuePlannerTest`, `AppUpdaterTest`, `WidgetLogicTest`, `LazyKeysTest`, `PlayerPaletteTest`, `AppearanceAccentsTest` | Ревизия/replacedTracks, загрузки/прогресс, события, реакции, апдейтер, Glance-геометрия, LazyKeys, палитра, акценты (`mood:drive`) |

## 3. In-App Обновление (`update/AppUpdater.kt` + `ui/components/AppUpdateDialog.kt`)

- Опрашивает `GET /v1/app-release/latest` → сравнивает `versionCode` с `BuildConfig.VERSION_CODE`.
- Скачивает APK с `GET /v1/app-release/apk` (единый origin) и запускает системный установщик через `FileProvider`.
- **Жёсткий инвариант подписи:** начиная с `v0.1.27` (`versionCode 37`), релизный APK в GitHub Releases и на сервере (`/v1/app-release/apk`) обязан быть подписан **одним и тем же release keystore** (иначе Android откажет в обновлении поверх установленного приложения). Переподписывать релизный APK debug-ключом запрещено.
- Проверка перед выкладкой: `apksigner verify` и `zipalign -c 4`.
