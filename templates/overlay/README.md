---
verified_at: {{today}}
owns: {{overlay_rel}}/ (Layer 2 local instance overlay)
breaks_if: меняются приватные коннекторы, инфраструктура деплоя или рабочие runbook инстанса
layer: local
doc_type: index
---

# Layer 2 — Local Instance Overlay (`{{overlay_rel}}`)

Локальный приватный оверлей этого инстанса KWhale. Дополняет публичный **Слой 1** (`agent/knowledge/`) деталями, которые **нельзя** публиковать в GitHub:
- приватные коннекторы (`kwhale-connectors-local` / `connectors.d/*.toml`);
- топология реального деплоя, reverse-proxy/Edge, GPU/Vulkan, `slskd`, бэкапы и DR;
- локальный журнал архитектурных решений и инцидентов.

> Обнаруженные репозитории: `{{repos_found}}` · Локальных коннекторов: `{{local_sources_count}}` (`{{local_sources_list}}`).

## Карта файлов Слоя 2

| Файл | Назначение |
|---|---|
| [`overlay-manifest.yaml`](overlay-manifest.yaml) | Манифест владения Слоя 2 (подхватывается `kwhale-dev` автоматически) |
| [`connectors-local/CONNECTORS_LOCAL.md`](connectors-local/CONNECTORS_LOCAL.md) | Приватные коннекторы, аутентификация, прокси, ловушки |
| [`infra/EDGE_INFRASTRUCTURE.md`](infra/EDGE_INFRASTRUCTURE.md) | Reverse proxy / Edge / TLS / DNS этого инстанса |
| [`infra/OPS_AND_RECOVERY.md`](infra/OPS_AND_RECOVERY.md) | Топология хоста, compose/`kwhale.toml`, бэкапы и восстановление |
| [`infra/BUILD_AND_RELEASES.md`](infra/BUILD_AND_RELEASES.md) | Локальные релизы, CI, подписи и зеркалирование |
| [`decisions/DECISIONS_AND_INCIDENTS.md`](decisions/DECISIONS_AND_INCIDENTS.md) | Локальные ADR и инциденты (append-only через `kwhale-dev append`) |
