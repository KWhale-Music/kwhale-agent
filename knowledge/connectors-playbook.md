---
verified_at: 2026-12-26 (server 85e7477)
owns: kwhale-v3/server-rs/crates/kwhale-connectors/**
breaks_if: меняется trait Connector, ExternalConnector (connectors.d/*.toml), HttpCore или source_accounts
layer: public
doc_type: playbook
---

# Плейбук коннекторов источников (`kwhale-connectors`)

Самодостаточное руководство по публичному слою коннекторов в Rust-бэкенде (`kwhale-v3/server-rs/crates/kwhale-connectors/`). Достаточно, чтобы LLM реализовала новый коннектор с нуля.

> **Граница слоёв:** публичный репозиторий содержит только контракт (`kwhale-connectors`). Реальные реализации 9 провайдеров живут в gitignored `kwhale-connectors-local/` и документируются в **Слое 2** (`<overlay>/connectors-local/CONNECTORS_LOCAL.md`).

## 1. Контракт `Connector` (`kwhale-connectors/src/lib.rs`)

```rust
#[async_trait]
pub trait Connector: Send + Sync {
    fn name(&self) -> &str;                       // стабильный slug: "deezer", "qobuz", ...
    async fn is_available(&self) -> bool { true } // false -> не участвует в поиске

    // Каталог (дефолты возвращают Ok(vec![]))
    async fn search(&self, query: &str, limit: usize) -> Result<Vec<TrackMeta>, ConnectorError>;
    async fn search_albums(&self, query: &str, limit: usize) -> Result<Vec<AlbumMeta>, ConnectorError>;
    async fn search_artists(&self, query: &str, limit: usize) -> Result<Vec<ArtistMeta>, ConnectorError>;
    async fn album_tracks(&self, external_id: &str) -> Result<Vec<TrackMeta>, ConnectorError>;
    async fn artist_albums(&self, external_id: &str) -> Result<Vec<AlbumMeta>, ConnectorError>;
    async fn artist_top_tracks(&self, external_id: &str) -> Result<Vec<TrackMeta>, ConnectorError>;

    // Стриминг и загрузка
    async fn resolve_stream(&self, external_id: &str, compat: bool) -> Result<Option<StreamInfo>, ConnectorError>;
    async fn download(&self, external_id: &str, dest_dir: &Path) -> Result<Option<(PathBuf, String)>, ConnectorError>;
    fn needs_assembly(&self, info: &StreamInfo) -> bool { false }
    async fn assemble_stream(&self, info: &StreamInfo, dest: &Path) -> Result<(), ConnectorError>;
    fn stream_decoder(&self, info: &StreamInfo, abs_offset: u64) -> Option<Box<dyn StreamDecoder>> { None }

    // Дополнительно: лирика, аккаунт/авторизация
    async fn fetch_lyrics(&self, external_id: &str) -> Result<Option<LyricsResult>, ConnectorError>;
    async fn check_account(&self) -> AccountState;
    async fn connect(&self, credentials: &serde_json::Value) -> Result<AccountState, ConnectorError>;
}
```

Шкала качества (`kwhale-connectors/src/lib.rs`):
`TIER_LOCAL` > `TIER_HIRES_FLAC` > `TIER_FLAC` > `TIER_MP3_320` > `TIER_MP3_128` > `TIER_AAC_128`.

## 2. Два способа подключения нового коннектора

### Способ A — Вкомпилированный Rust-коннектор (`kwhale-connectors-local`)
1. Создайте файл `kwhale-v3/server-rs/crates/kwhale-connectors-local/src/sources/<slug>.rs`.
2. Реализуйте `Connector` и зарегистрируйте фабрику через `inventory`:
   ```rust
   inventory::submit!(kwhale_connectors::ConnectorFactory {
       name: "<slug>",
       build: |ctx| Box::new(MyConnector::new(ctx.clone())),
   });
   ```
3. `kwhale-connectors-local/build.rs` **автоматически** обнаруживает все `src/sources/*.rs` (кроме `mod.rs`) и генерирует `sources_auto.rs` — править `lib.rs` не нужно.
4. Добавьте описание UI/полей авторизации в `kwhale-connectors/src/source_accounts.rs` (`SOURCE_SPECS`), если коннектор требует логин через `/admin`.

### Способ B — Drop-in внешний коннектор без перекомпиляции (`connectors.d/*.toml`)
Реализация: `kwhale-connectors/src/external.rs` (`ExternalConnector`, `load_external_connectors`).
Положите TOML-манифест в `connectors.d/<slug>.toml` и перезапустите `kwhale-server` (может добавлять новый источник или переопределять встроенный по `name`):
- **`transport = "stdio_json_rpc"`** — запускаемый бинарь/скрипт, читает 1 JSON-строку запроса из stdin, пишет 1 JSON-строку ответа в stdout.
- **`transport = "http_json"`** — POST JSON на локальный HTTP-эндпоинт.

## 3. Инфраструктура (`ConnectorContext` и `HttpCore`)

- **`ConnectorContext`** (`kwhale-connectors/src/lib.rs`):
  - `ctx.get_payload(name)` / `ctx.update_payload(name, json)` — шифрованное (AES-GCM, `ACCOUNTS_ENC_KEY`) хранение токенов/cookies в `source_accounts`.
  - `ctx.cache_get(key)` / `ctx.cache_put(key, val, ttl)` — кеш метаданных.
  - `ctx.httpcore` — общий `HttpCore`.
- **`HttpCore`** (`kwhale-connectors/src/httpcore.rs`):
  - `httpcore.client(source)` — `reqwest::Client` с настроенным прокси для источника;
  - `httpcore.throttle(host)` — per-host rate limiter;
  - маршрутизация прокси: `SOURCE_PROXY_<UPPER_NAME>` → `SOURCE_PROXY_DEFAULT` → `VPN_PROXY` (плюс runtime-настройки из таблицы `proxy_settings` через `/admin`).
- **`dash.rs`** (`kwhale-connectors/src/dash.rs`): `parse_manifest`, `parse_m3u8`, `fetch_concat`, `assemble_concat` — для DASH/HLS сегментных потоков (`needs_assembly = true`).
- **`StreamDecoder`**: используется для потокового расшифровывания на лету (например, поблочный Blowfish/AES при HTTP Range-запросах с произвольным `abs_offset`).

## 4. Типовые ловушки

| Симптом | Причина | Проверка / Фикс |
|---|---|---|
| Коннектор не опрашивается в поиске | `is_available()` вернул `false` или статус в `source_accounts` != `connected` | Проверьте `source_accounts.rs` (`S_CONNECTED`) и `check_account()` |
| Источник возвращает 403/timeout в регионе | Не настроен `SOURCE_PROXY_<NAME>` или прокси не видит домен | Проверьте `HttpCore::proxy_for` и скилл `kwhale-proxy` |
| Range-перемотка сломана на зашифрованном стриме | `stream_decoder` не выравнивает `abs_offset` по границе блока | Проверьте offset alignment и тест на `abs_offset > 0` |
| Публичный CI падает из-за `kwhale-connectors-local` | В CI нет gitignored-крейта, фича `local-connectors` должна быть опциональной | См. `kwhale-server/Cargo.toml` (`feature = "local-connectors"`) |

## 5. Тестирование

```bash
cd kwhale-v3/server-rs
CARGO_BUILD_JOBS=4 cargo test -p kwhale-connectors
# Если в инстансе есть приватный оверлей:
CARGO_BUILD_JOBS=4 cargo test -p kwhale-connectors-local
```

## 6. Что НЕ покрывается этим документом

- Реальные токены, cookies, секреты, крипто-ключи, обходы API и статус конкретных 9 провайдеров (`deezer`, `icm`, `qobuz`, `soundcloud`, `tidal`, `vk`, `yandex`, `ytmusic`, `zvuk`) — это **Слой 2**: `<overlay>/connectors-local/CONNECTORS_LOCAL.md`.
- Сетевая конфигурация VPN/sing-box конкретного хоста — Слой 2 (`<overlay>/infra/`) и скилл `kwhale-proxy`.
