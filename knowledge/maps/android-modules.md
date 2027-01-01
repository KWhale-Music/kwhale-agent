---
verified_at: 2027-01-01 · server 6faaa28 · android 99b0a57 · desktop 623b076 · discord 154a2a7 · agent 7026275
owns: kwhale-android/{core,app}/src/**
breaks_if: добавляется модуль, экран, sheet, виджет или юнит-тест в kwhale-android
layer: public
doc_type: map
---

# Auto-Generated Map: Android Modules, Screens & Tests (`0.1.32+`)

> Generated deterministically by `kwhale-dev rebuild-maps`. Do not edit inside `auto` markers.

<!-- auto:start:android_modules -->
| Gradle module | Main `.kt` | LOC | Packages / focus |
|---|---:|---:|---|
| `:core:model` | 1 | 101 | `model` |
| `:core:network` | 14 | 2236 | `network`, `network/model` |
| `:core:player` | 2 | 401 | `player` |
| `:core:design` | 4 | 880 | `design` |
| `:app` | 69 | 25677 | `analytics`, `data`, `download`, `java/org/dueattendant149/kwhale`, `player`, `ui`, `ui/components`, `ui/player`, `ui/screens`, `ui/sheets`, `update`, `util`, `widget` |

### Key App Files (`:app`)

- **Player & Cache** (`app/src/main/java/org/dueattendant149/kwhale/player/`): `AuthHttpDataSourceFactory.kt`, `Media3Player.kt`, `PlaybackCache.kt`, `PlaybackService.kt`, `PlayerExtras.kt`, `QueuePrefetcher.kt`, `SchemeRoutingDataSource.kt`
- **Data & Offline** (`app/src/main/java/org/dueattendant149/kwhale/data/`): `CacheSnapshots.kt`, `ContentCache.kt`, `LibraryRepository.kt`, `RemoteMappers.kt`, `ReplacedTrackStore.kt`, `SearchSession.kt`, `TrackReactionStore.kt`, `TrackUploadHelper.kt`
- **Downloads** (`app/src/main/java/org/dueattendant149/kwhale/download/`): `BatchDownloadWorker.kt`, `DownloadActionReceiver.kt`, `DownloadObserver.kt`, `DownloadQueueStore.kt`, `DownloadStore.kt`, `DownloadWorker.kt`, `Downloads.kt`, `TrackDownloader.kt`
- **Glance Widget** (`app/src/main/java/org/dueattendant149/kwhale/widget/`): `PlayerSnapshotStore.kt`, `PlayerWidget.kt`, `WidgetActions.kt`, `WidgetLogic.kt`, `WidgetStatePublisher.kt`
- **Screens** (`app/src/main/java/org/dueattendant149/kwhale/ui/screens/`): `AppearanceScreen.kt`, `ArtistAllScreen.kt`, `CollectionComponents.kt`, `CollectionScreen.kt`, `DownloadsScreen.kt`, `HistoryScreen.kt`, `HomeScreen.kt`, `LibraryAllScreen.kt`, `LibraryModels.kt`, `LibraryScreen.kt`, `ProfileScreen.kt`, `SearchScreen.kt`, `SettingsScreen.kt`
- **Sheets** (`app/src/main/java/org/dueattendant149/kwhale/ui/sheets/`): `AddToPlaylistSheet.kt`, `CensorshipReportSheet.kt`, `LyricsSheet.kt`, `QueueSheet.kt`, `ShareSheet.kt`, `SharedTrackSheet.kt`, `TrackInfoSheet.kt`, `TrackMenuSheet.kt`
- **Player UI & Components** (`app/src/main/java/org/dueattendant149/kwhale/ui/components/`): `AccountEditDialog.kt`, `AppUpdateDialog.kt`, `ExpressiveSheets.kt`, `KwhaleComponents.kt`, `LazyKeys.kt`, `MiniPlayer.kt`, `NetworkErrorFormat.kt`, `QueuePagerSync.kt`

### Unit Tests

- `app/src/test/java/org/dueattendant149/kwhale/LibraryAndDownloadTest.kt`
- `app/src/test/java/org/dueattendant149/kwhale/analytics/EventTrackerTest.kt`
- `app/src/test/java/org/dueattendant149/kwhale/data/LibraryRepositoryTest.kt`
- `app/src/test/java/org/dueattendant149/kwhale/data/ReplacedTrackStoreTest.kt`
- `app/src/test/java/org/dueattendant149/kwhale/data/TrackReactionStoreTest.kt`
- `app/src/test/java/org/dueattendant149/kwhale/player/PlaybackStateTest.kt`
- `app/src/test/java/org/dueattendant149/kwhale/player/QueuePlannerTest.kt`
- `app/src/test/java/org/dueattendant149/kwhale/ui/components/LazyKeysTest.kt`
- `app/src/test/java/org/dueattendant149/kwhale/ui/player/PlayerPaletteTest.kt`
- `app/src/test/java/org/dueattendant149/kwhale/ui/screens/AppearanceAccentsTest.kt`
- `app/src/test/java/org/dueattendant149/kwhale/update/AppUpdaterTest.kt`
- `app/src/test/java/org/dueattendant149/kwhale/widget/WidgetLogicTest.kt`
- `core/design/src/test/java/org/dueattendant149/kwhale/design/KwhaleThemeContrastTest.kt`
- `core/network/src/test/kotlin/org/dueattendant149/kwhale/network/ApiClientSessionRaceTest.kt`
- `core/network/src/test/kotlin/org/dueattendant149/kwhale/network/AuthInterceptorTest.kt`
- `core/network/src/test/kotlin/org/dueattendant149/kwhale/network/KwhaleApiTest.kt`
- `core/network/src/test/kotlin/org/dueattendant149/kwhale/network/RustContractTest.kt`
- `core/network/src/test/kotlin/org/dueattendant149/kwhale/network/ServerUrlTest.kt`
- `core/network/src/test/kotlin/org/dueattendant149/kwhale/network/TokenStoreTest.kt`
- `core/player/src/test/kotlin/org/dueattendant149/kwhale/player/QueuePlannerTest.kt`
<!-- auto:end:android_modules -->
