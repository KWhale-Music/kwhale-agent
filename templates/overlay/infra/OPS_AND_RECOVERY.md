---
verified_at: {{today}}
owns: kwhale-v3/server-rs/docker-compose.rust.yml, kwhale-v3/kwhale.toml, instance ops & DR
breaks_if: меняются compose-сервисы, тома PostgreSQL, переменные окружения или процедура восстановления
layer: local
doc_type: runbook
---

# Operations & Disaster Recovery (Local Instance)

> Слой 2 (приватный оверлей инстанса). Общая документация по `kwhale-cli` и `kwhale-server` — в Слое 1: `agent/knowledge/rust/cli-ops.md`.

## 1. Обнаруженные файлы оркестрации

{{compose_files_list}}

## 2. Топология хоста

- TODO: Укажите хост, рабочий каталог стека, Docker/Podman compose-проект, volume PostgreSQL (`pgdata`), порты и аппаратные профили (CPU/GPU/Vulkan, `slskd`, `sing-box`).

## 3. Ежедневные команды (`kwhale-cli`)

```bash
kwhale doctor
kwhale status
kwhale backup
kwhale logs api -n 100
```

## 4. Аварийное восстановление (DR)

```bash
kwhale restore /path/to/backup.dump
```
