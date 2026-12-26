---
verified_at: {{today}}
owns: kwhale-v3/server-rs/crates/kwhale-connectors-local/**
breaks_if: добавляется/меняется источник в kwhale-connectors-local или меняется proxy/auth схема
layer: local
doc_type: spec
---

# Private Local Connectors (`kwhale-connectors-local`)

> Слой 2 (приватный оверлей инстанса). Публичный контракт `Connector` trait, `HttpCore`, `ExternalConnector` (`connectors.d/*.toml`) и общий плейбук описаны в Слое 1: `agent/knowledge/connectors-playbook.md`.

## Обнаруженные модули (auto)

<!-- auto:start:connectors_local_table -->
_(run `kwhale-dev rebuild-maps` to populate)_
<!-- auto:end:connectors_local_table -->

## Матрица источников инстанса

TODO: Заполните реальный статус, способ авторизации, `SOURCE_PROXY_*` и ловушки для ваших локальных коннекторов.

| Источник | Авторизация (`/admin`) | Прокси (`SOURCE_PROXY_*`) | Стриминг / Ловушки |
|---|---|---|---|
| `example` | TODO: token / cookies / none | TODO: direct / sing-box | TODO: key quirks |

## Заметки и изменения (append via `kwhale-dev append --kind connector_note`)
