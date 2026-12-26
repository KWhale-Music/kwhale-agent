---
verified_at: 2026-12-26 (android d7fd983)
owns: kwhale-android/core/design/**, kwhale-android/app/src/main/java/org/dueattendant149/kwhale/{ui,widget}/**
breaks_if: меняется дизайн-система M3 Expressive, структура экранов/шитов, LazyKeys или Glance-виджет
layer: public
doc_type: spec
---

# Android (`0.1.32+`) — M3 Expressive UI и Glance 1.2 Виджет

Ветка `refactor/m3-compose-widget-rust` завершила полный переход на **Material 3 Expressive** (`material3:1.4.0-alpha17`) и переписанный с нуля **Glance 1.2** виджет плеера.

## 1. Дизайн-система (`:core:design`)

| Файл | Содержимое и инварианты |
|---|---|
| `KwhaleTheme.kt` | `KwhaleTheme`, `ThemeMode`, `KwhaleAccent`, `KwhaleAccents` поверх `MaterialExpressiveTheme`. Контраст акцентов проверяется юнит-тестом `KwhaleThemeContrastTest` (WCAG) |
| `KwhaleAccentCatalog.kt` | Каталог пресетов акцентов и dynamic color |
| `KwhaleExpressive.kt` | Выразительные компоненты M3E: `KwhaleLoadingIndicator`, `KwhaleCenteredLoading`, `ProceduralCoverArt`, 48dp connected button groups |
| `KwhaleDesign.kt` | `KwhaleSpacing`, `KwhaleMotion`, `rememberReducedMotionEnabled`, `KwhaleCoverPalette`, `KwhalePlural` |

## 2. Навигация, экраны и шиты (`:app/ui/`)

- **Корневой shell:** `ui/KwhaleRoot.kt` — единый навигационный граф, нижняя панель, `MiniPlayer`, хост модальных шитов и полноэкранного `PlayerScreen`.
- **Полноэкранный плеер:**
  - `ui/PlayerScreen.kt` (`PlayerHeader`, `PlayerArtworkCard`, `PlayerPrimaryControls`, `PlayerSecondaryActionsRow`)
  - `ui/player/PlayerControls.kt` (`CookieMorphShape`, `EqualizerIndicator`, `PlayerSeekBar`, `PlayerBackground`)
  - `ui/player/PlayerPalette.kt` (`PlayerDynamicPalette`, `rememberPlayerPalette` — извлечение палитры обложки без инверсии темы)
  - `ui/player/FastStackBlurTransformation.kt` — быстрый downsampled stack-blur для фона плеера (нельзя заменять тяжёлым полноразмерным blur на Canvas!)
  - `ui/components/QueuePagerSync.kt` — двусторонняя синхронизация горизонтального свайпа обложки с очередью Media3
- **Экраны (`ui/screens/`):** `HomeScreen`, `SearchScreen`, `LibraryScreen`, `LibraryAllScreen`, `CollectionScreen` (+ `CollectionComponents`), `ArtistAllScreen`, `DownloadsScreen`, `HistoryScreen`, `ProfileScreen`, `SettingsScreen`, `AppearanceScreen`.
- **Модальные шиты (`ui/sheets/` + `ui/components/ExpressiveSheets.kt`):** `TrackMenuSheet`, `AddToPlaylistSheet`, `QueueSheet`, `LyricsSheet`, `TrackInfoSheet`, `CensorshipReportSheet`, `ShareSheet`, `SharedTrackSheet`.
- **Общие компоненты (`ui/components/`):** `KwhaleComponents.kt`, `MiniPlayer.kt`, `AccountEditDialog.kt`, `AppUpdateDialog.kt`, `NetworkErrorFormat.kt`, **`LazyKeys.kt`**.

> **Инвариант `LazyKeys.kt`:** все ключи элементов в `LazyColumn` / `LazyRow` обязаны формироваться через хелперы `LazyKeys.kt` (с префиксом секции/контекста) и задавать `contentType`, чтобы дублирующиеся треки в разных секциях или плейлисте никогда не роняли Compose с `Key already used`.

## 3. Glance 1.2 Виджет плеера (`:app/widget/`)

Полностью переписан (stateless Glance `Preferences` + **`SizeMode.Exact`** + pure Material You 3-button layout):

| Файл | Назначение |
|---|---|
| `PlayerWidget.kt` | `GlanceAppWidget` (`SizeMode.Exact`): адаптивная раскладка для узких (`180×156dp`) и широких размеров, только 3 транспортные кнопки (Prev / Play-Pause / Next) |
| `WidgetLogic.kt` | Чистая JVM-логика расчёта лейаута и состояний (`WidgetUiState`, `resolveWidgetUiState`, `widgetLayoutSpec(widthDp, heightDp)`, `emptyUsesCompactLayout`, `formatWidgetError`) — покрыта `WidgetLogicTest` |
| `WidgetStatePublisher.kt` | Публикует снапшоты из `Media3Player` / `PlaybackService` в `PlayerSnapshotStore` и обновляет инстансы Glance |
| `PlayerSnapshotStore.kt` | Персистентное хранилище последнего снапшота плеера (выживает после смерти процесса, восстанавливает очередь по тапу) |
| `WidgetActions.kt` | `ActionCallback` для кнопок управления (запуск/возобновление `PlaybackService` при холодном старте) |

## 4. Тестирование UI и виджета

```bash
cd kwhale-android
./gradlew :core:design:test :app:testDebugUnitTest --tests "*WidgetLogicTest*" --tests "*LazyKeysTest*" --tests "*PlayerPaletteTest*" --max-workers=2
```
