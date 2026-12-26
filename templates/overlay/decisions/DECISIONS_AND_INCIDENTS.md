---
verified_at: {{today}}
owns: instance architectural decisions and incident postmortems
breaks_if: принято новое архитектурное решение или устранён инцидент без записи
layer: local
doc_type: log
---

# Decisions & Incidents Log (Local Instance)

> Append-only журнал Слоя 2. Для добавления записей агентам рекомендуется использовать:
> `kwhale-dev append --kind incident|decision|adr --title "..." --body "..." --files ...`

## Entries
