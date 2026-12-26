---
name: kwhale-proxy
domain: dev
description: Подключение коннекторов Rust-сервера KWhale и агент-парсеров к VPN/proxy — HttpCore (kwhale-connectors/src/httpcore.rs), SOURCE_PROXY_* маршрутизация, таблица proxy_settings, sing-box, диагностика «источник не ходит». Использовать, когда источник недоступен из региона, стримы падают по таймауту или нужно настроить/проверить проксирование.
---

# KWhale Proxy — Маршрутизация источников через VPN/Proxy (Rust)

## 1. Где реализовано в Rust-бэкенде

- **`kwhale-v3/server-rs/crates/kwhale-connectors/src/httpcore.rs`**:
  - `HttpCore::proxy_for(source)` и `HttpCore::fallback_proxy_for(source)`
  - `load_proxy_settings` / `get_proxy_settings` / `update_proxy_settings` (таблица `proxy_settings`, управление через `/admin` → `/admin/api/proxy`)
  - `client(source)` — кэшированный `reqwest::Client` (rustls + socks/http proxy)
  - `throttle(host)` — per-host rate limiter
- **`kwhale-v3/server-rs/crates/kwhale-core/src/config.rs`**: переменные `PROXY_ENABLED`, `VPN_PROXY`, `SOURCE_PROXY_DEFAULT`, `SOURCE_PROXY_<UPPER_SOURCE>`, `SHAZAM_PROXY`.

## 2. Порядок приоритетов маршрутизации

1. Runtime-настройки из таблицы `proxy_settings` (если заданы в `/admin` и включён `PROXY_ENABLED`).
2. `SOURCE_PROXY_<UPPER_NAME>` (например, `SOURCE_PROXY_DEEZER`, `SOURCE_PROXY_TIDAL`, `SOURCE_PROXY_QOBUZ`, `SOURCE_PROXY_YTMUSIC`, `SOURCE_PROXY_SOUNDCLOUD`, `SOURCE_PROXY_ICM`).
   - Значение `direct` / `none` явно отключает прокси для данного источника (полезно для локальных региональных площадок).
3. `SOURCE_PROXY_DEFAULT` → `VPN_PROXY` (например, `socks5h://singbox:1080` или `http://proxy:8080`).

> Используйте **`socks5h://`** (а не `socks5://`), чтобы DNS резолвился на стороне прокси, а не локального провайдера!

## 3. Диагностика «источник не ходит»

1. Проверь `proxy_settings` и `SOURCE_PROXY_*` в окружении контейнера `api` / `downloader` / `replacement` (не печатая секреты!).
2. Проверь, подключена ли compose-сеть прокси (например, `singbox_net` из `docker-compose.singbox.yml` или локального override — детали конкретного хоста см. в Слое 2: `<overlay>/infra/OPS_AND_RECOVERY.md` и `<overlay>/connectors-local/CONNECTORS_LOCAL.md`).
3. Проверь, что источник вызывает `ctx.httpcore.client(self.name())`, а не `reqwest::Client::new()` в обход прокси!
4. Проверь health коннектора через `POST /admin/api/sources/{name}/check` и тесты `cargo test -p kwhale-connectors httpcore`.

## 4. Правила безопасности

- Никогда не коммитьте реальные адреса VPN/прокси, учётные данные прокси и хост-специфичные `docker-compose.override.yml` в публичный git (Слой 1). Вся реальная сетевая топология живёт в Слое 2 (`<overlay>/infra/`).
