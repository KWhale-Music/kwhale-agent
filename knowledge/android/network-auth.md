---
verified_at: 2026-12-26 (android d7fd983)
owns: kwhale-android/core/network/**
breaks_if: меняется KwhaleApi, ApiClient, интерцепторы, шифрование TokenStore или wire DTO
layer: public
doc_type: spec
---

# Android (`0.1.32+`) — Сеть, Single-Origin и Шифрованная Авторизация (`:core:network`)

Весь сетевой стек живёт в чистом модуле `kwhale-android/core/network/` (~2.2k LOC) поверх **OkHttp 4.12** и **kotlinx.serialization** (без Retrofit).

## 1. Ключевые классы (`core/network/src/main/kotlin/org/dueattendant149/kwhale/network/`)

| Файл | Классы и ответственность |
|---|---|
| `KwhaleApi.kt` | Высокоуровневый клиент всех `/v1` эндпоинтов (~90 методов: auth, home, search, tracks/albums/artists, playlists, library/revision, mixes, share, releases). Точная сверка методов с Rust: `kwhale-dev trace <path>` |
| `ApiClient.kt` | Исполнение HTTP-запросов на OkHttp: cancellable streaming, сериализованный `refreshSession()`/`ensureFreshSession()`, автоматические retry на транзиентные `IOException` для идемпотентных `GET`, разбор RFC 7807 `Problem` → `ApiException` |
| `Interceptors.kt` | `HostPolicyInterceptor` (строгий single-origin: отклоняет любой запрос к неразрешённому хосту) + `AuthInterceptor` (подстановка `Bearer`, перехват `401` и однократный refresh без гонок) |
| `TokenStore.kt` | `TokenStore`, `InMemoryTokenStore` (для тестов), `AndroidKeystoreSessionCipher` (AES-GCM через Android Keystore), `EncryptedTokenStore` (безопасное хранение `accessToken` + `refreshToken`) |
| `ServerUrl.kt` | Нормализация URL сервера (`https://`, локальные/LAN адреса, извлечение хоста для `HostPolicyInterceptor`) |
| `ApiFactory.kt` + `ApiConfig.kt` | Сборка разделённых OkHttp-диспетчеров (чтобы тяжёлые загрузки/стриминг не блокировали мелкие API-запросы) |
| `ApiException.kt` | Исключение с RFC 7807 `status`, `problem.code`, `problem.detail` (форматируется для UI в `app/.../ui/components/NetworkErrorFormat.kt`) |
| `model/*.kt` | Wire-DTO: `AuthModels`, `CatalogModels`, `CommonModels`, `LibraryModels` (включая `ReplacedTrackEntry`, `LibraryRevision`), `RecommendationModels`, `ShareModels` |

## 2. Критические инварианты сети и авторизации

1. **Single-Origin (`HostPolicyInterceptor`):** клиент никогда не ходит напрямую на внешние CDN. Если сервер ошибочно отдаст внешний URL обложки/стрима, интерцептор заблокирует запрос.
2. **Никакого ложного разлогина (`AuthInterceptor`):**
   - При `IOException` / таймауте / `5xx` на `/v1/auth/refresh` сессия в `TokenStore` **НЕ очищается** — пользователь не вылетает на экран логина в метро/лифте.
   - Очистка `TokenStore` допустима только при явном HTTP `401` от refresh-эндпоинта.
3. **Защита от гонки ротации refresh-токена:**
   - Параллельные `401` на нескольких запросах проходят через один lock с параметром `staleAccessToken`: второй поток видит, что токен уже обновлён, и повторяет запрос с новым access token без повторного вызова `/v1/auth/refresh`.
4. **Совместимость с Rust-бэкендом (`RustContractTest.kt`):**
   - Поддержка мульти-артистов (`ArtistCredit`), строковых ID, `replacedTracks` и всех опциональных полей `kwhale-api/src/dto.rs` (неизвестные поля JSON игнорируются `ignoreUnknownKeys = true`).
5. **Отменяемость (`CancellationException`):**
   - Стриминговые и GET-вызовы в `ApiClient.kt` отменяют underlying OkHttp `Call` при отмене корутины.

## 3. Тестирование модуля `:core:network`

```bash
cd kwhale-android
./gradlew :core:network:test --max-workers=2
```
Тест-сьюты: `AuthInterceptorTest`, `KwhaleApiTest`, `RustContractTest`, `ServerUrlTest`, `TokenStoreTest`.
