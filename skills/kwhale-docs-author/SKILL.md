---
name: kwhale-docs-author
domain: dev
description: Интерфейс и регламент дописывания документации KWhale другими агентами — выбор правильного слоя (Layer 1 public vs Layer 2 local), определение затронутых файлов через kwhale-dev targets, безопасное добавление ADR/инцидентов/симптомов через kwhale-dev append, пересборка авто-карт rebuild-maps, гейт verify и создание Слоя 2 на новой машине (init-overlay). Активировать после правок кода, при обновлении доков или при разворачивании KWhale в новом инстансе.
---

# KWhale Docs Author — Протокол обновления документации для агентов

Используй этот 3-шаговый интерфейс после любых значимых изменений в коде, чтобы документация оставалась правдивой и пригодной для локальных моделей.

## 1. Главное правило: какой слой править?

| Что изменилось | Куда писать | Инструмент |
|---|---|---|
| Архитектура, Rust-крейты, HTTP-роуты `/v1`, SQL `schema.sql`, Android `0.1.32+`, Desktop/Discord, публичный `kwhale-connectors`, общий симптом бага | **Слой 1** (`agent/knowledge/`) — **СТРОГО без IP, секретов, абсолютных путей и приватных коннекторов!** | Правка карточки + `kwhale-dev rebuild-maps` или `kwhale-dev append --kind symptom` |
| Приватные коннекторы (`kwhale-connectors-local`), реальная инфра (IP, Edge/Caddy, GPU/Vulkan, `slskd`), локальный деплой, инциденты и ADR инстанса | **Слой 2** (`<overlay>/`, обычно `docs/`) | Правка файла в `<overlay>/` или `kwhale-dev append --kind incident\|decision\|adr\|connector_note` |
| Авто-таблицы крейтов, роутов, SQL, модулей Android, `connectors_local_table` | **НИКОГДА не править руками!** | `kwhale-dev rebuild-maps` (обновляет `<!-- auto:start:... -->` блоки + FTS5 индекс) |

## 2. Протокол обновления за 3 шага

### Шаг 1 — Узнать, какие доки затронуты
```bash
kwhale-dev targets
# или через MCP: docs_targets_for_changes()
```
Инструмент сопоставит текущий `git diff` с `agent/knowledge/docs-manifest.yaml` + `<overlay>/overlay-manifest.yaml` и вернёт точный список документов (`doc`, `layer`, `guidance`, `rebuild_maps`).

### Шаг 2 — Внести правку правильным способом
- **Новый симптом бага / ADR / инцидент / заметка по коннектору** — не редактируй вручную заголовки, вызови:
  ```bash
  kwhale-dev append --kind symptom --area "Rust Stream" --title "..." --body "..." --files kwhale-v3/server-rs/...
  # или для Слоя 2:
  kwhale-dev append --kind incident --title "..." --body "..." --files ...
  ```
  (Через MCP: `docs_append_entry(...)` — автоматически ставит дату, коммиты и блокирует утечку приватных данных в Слой 1.)
- **Правка прозы карточки** — обнови нужный раздел (держи карточку компактной, ≤250–300 строк) и обнови `verified_at` в YAML frontmatter.
- **Если добавлен новый документ** — обязательно:
  1. добавь 5-полевой frontmatter (`verified_at`, `owns`, `breaks_if`, `layer`, `doc_type`);
  2. зарегистрируй документ в `agent/knowledge/docs-manifest.yaml` (Слой 1) или `<overlay>/overlay-manifest.yaml` (Слой 2) и добавь ссылку в `INDEX.md` / `<overlay>/README.md`.

### Шаг 3 — Пересобрать авто-карты и прогнать гейт
```bash
kwhale-dev rebuild-maps
kwhale-dev verify
# Через MCP: docs_rebuild_maps() -> docs_verify()
```
`kwhale-dev verify` обязан вернуть `"ok": true` (0 ошибок: все ссылки живые, все штампы на месте, 0 утечек IP/абсолютных путей/секретов в Слой 1).

## 3. Создание Слоя 2 в новом инстансе (переносимость)

На чистой машине с локальным git (где нет приватной папки `docs/`):
```bash
kwhale-dev init-overlay                # создаст каркас Слоя 2 + автоопределит compose и connectors-local
kwhale-dev overlay-status              # покажет незаполненные TODO и недокументированные коннекторы
kwhale-dev index && kwhale-dev verify  # переиндексирует оба слоя и проверит целостность
```
Путь оверлея можно переопределить через `--dir <path>`, env `KWHALE_OVERLAY_DIR` или локальный gitignored `.kwhale-workspace.toml`:
```toml
overlay_dir = "kwhale-local"
```
