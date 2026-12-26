---
verified_at: {{today}}
owns: instance reverse proxy / edge / TLS / DNS
breaks_if: меняются домены, reverse-proxy конфиг, заголовки кеширования или bypass-правила
layer: local
doc_type: runbook
scope: infra-ops
---

# Edge & Reverse Proxy Infrastructure (Local Instance)

> Слой 2 (приватный оверлей инстанса). Этот файл не коммитится в публичные репозитории.

## 1. Домены и маршрутизация

- TODO: Укажите домены (API/origin, Edge/CDN, test), reverse proxy (Caddy/Nginx) и внутренний порт `kwhale-server` (по умолчанию `127.0.0.1:19001 -> 8000`).
- `/admin` и `/admin/api/*` должны быть ограничены на внешнем контуре (LAN / VPN / ACL).
- Стриминг (`/v1/tracks/{id}/stream` и `/v1/tracks/{id}/stream/{quality}`) обязан пропускать HTTP `Range` (`206 Partial Content`) и заголовок `X-Bypass-Edge: 1`.

## 2. Проверка работоспособности

```bash
curl -fsS http://127.0.0.1:19001/v1/health
```
