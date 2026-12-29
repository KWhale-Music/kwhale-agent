---
verified_at: 2026-12-29 (server ad37457 v3.0.0-beta.1)
owns: kwhale-v3/server-rs/crates/kwhale-server/**, kwhale-v3/server-rs/crates/kwhale-cli/**, kwhale-v3/server-rs/docs/SHADOW_RUN_AND_CUTOVER.md
breaks_if: меняются роли kwhale-server, подкоманды kwhale-cli, формат kwhale.toml или процедура DR/shadow-tee
layer: public
doc_type: runbook
---

# Rust Backend — Бинарь `kwhale-server`, `kwhale-cli` и Shadow Cutover

Весь Rust-бэкенд поставляется двумя бинарями: `kwhale-server` (сервер и все воркеры) и `kwhale` (`kwhale-cli` — L2 CLI управления инстансом и DR, см. `ADR 005`).

## 1. Роли бинаря `kwhale-server` (`crates/kwhale-server/src/main.rs`)

| Роль (`kwhale-server <role>`) | Назначение |
|---|---|
| `api` | Axum HTTP-сервер (`/v1`, `/admin`, `/share`, `/share/embed`, `/healthz`); при старте вызывает `ensure_seed_user` |
| `downloader` | Фоновый воркер `download_jobs` (`kwhale_media::downloader::run_worker`) |
| `indexer` | Индексатор `tags` / `audio` / `text` (`kwhale_rec::indexer::run_worker`; стадия `dsp` идёт в отдельном контейнере `dsp`) |
| `replacement` | Воркер replacement v3 (`kwhale_replacement::worker::run_worker`) |
| `migrate` | Применение `apply_schema` и bootstrap seed-пользователя (одноразовый init-шаг) |
| `shadow-tee` | Async read-only mirror-прокси (`shadow_tee.rs`) для безопасного сравнения ответов старого и нового API перед переключением прода |
| `gigaam-encode --manifest <path>` | Короткоживущий дочерний процесс GigaAM FFI (100% освобождение VRAM при выходе) |
| `repair [--merge-isrc] [--enrich-metadata] [--dry-run]` | Обслуживание каталога и слияние дубликатов |
| `transcode [--backfill] [--workers N]` | Прогрев WebM Opus транскод-библиотек |
| `quality [--limit N]` | Проверка аудио-качества и фейковых FLAC |
| `eval-rec` | Офлайн-бенчмарк рекомендаций (`kwhale_rec::eval_rec::run_cli`) |

## 2. L2 Deployment CLI `kwhale` (`crates/kwhale-cli/src/`)

Единый конфигурационный файл инстанса: **`kwhale.toml`** (права `0600`, схема в `config.rs`, генерация compose/env/slskd/systemd в `render.rs`).

| Группа | Подкоманды | Модуль |
|---|---|---|
| **Инициализация и конфиг** | `init`, `adopt` (импорт старого `.env`/`data/`), `apply`, `render`, `doctor` | `init.rs`, `adopt.rs`, `render.rs`, `doctor.rs` |
| **Жизненный цикл стека** | `up`, `down` (сохраняет `pgdata`), `restart`, `status`, `logs`, `health`, `update` (с pre-backup), `uninstall` (`--purge-data` только явно) | `compose.rs` |
| **БД и DR** | `migrate`, `backup` (custom-format `pg_dump` ≥ 1 MiB + проверка TOC), `restore` (восстановление в staging БД `kwhale_restore` → атомарный swap!) | `dr.rs` |
| **Обновления (SemVer / GHCR / APK)** | `update [--check] [--only ...] [--channel ...] [--mode image\|source] [--version ...]` — pure-Rust SemVer 2.0.0, GHCR pull + `:prev` rollback, парсер AXML `AndroidManifest.xml` и SHA-256 стейджинг APK (секция `[updates]` в `kwhale.toml`) | `updater.rs`, `config.rs` |
| **Модели и утилиты** | `models` (GigaAM артефакты и профили железа), `slskd-share` (хардлинк-витрина FLAC), `android-release`, `desktop-release` | `models.rs`, `slskd_share.rs`, `extras.rs` |

## 3. Compose-стек и Shadow Run

- Корневой `kwhale-v3/docker-compose.yml` по умолчанию запускает **Rust v3** (через параметризованные GHCR-образы `ghcr.io/kwhale-music/kwhale-{server,dsp,replacement}:<tag>`, legacy Python вынесен в `docker-compose.legacy-python.yml`).
- Локальная сборка Rust-стека: `kwhale-v3/server-rs/docker-compose.rust.yml` (сервисы: `postgres`, `api`, `downloader`, `indexer`, `dsp`, `slskd`, `replacement`).
- Теневой прогон перед cutover: `kwhale-v3/server-rs/docker-compose.shadow.yml` + runbook `kwhale-v3/server-rs/docs/SHADOW_RUN_AND_CUTOVER.md` (отдельная БД `kwhale_shadow`, `shadow-tee` с non-blocking mirroring и лимитом `max_inflight` / `shadow_timeout_ms`).
- Продовая специфика конкретного хоста (IP, тома, GPU, Caddy/Edge) хранится строго в **Слое 2**: `<overlay>/infra/OPS_AND_RECOVERY.md`.

## 4. Тестирование `kwhale-cli`

```bash
cd kwhale-v3/server-rs
CARGO_BUILD_JOBS=4 cargo test -p kwhale-cli
```
