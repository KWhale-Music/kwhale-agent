# KWhale Agent (`kwhale-agent`)

[English version](README.md)

Агентский репозиторий **KWhale** жёстко разделён на **два независимых контура**, чтобы работа с музыкальной библиотекой/плейлистами и работа с исходным кодом никогда не смешивались ни в коде, ни в MCP-тулах, ни в контексте локальной модели:

| Контур | Назначение | Точки входа | Скиллы (`domain`) |
|---|---|---|---|
| **A. User / Playlists** | Работа с аккаунтом KWhale по `/v1`: вход, парсинг и импорт плейлистов (Яндекс, SoundCloud, YTM, VK, текст, yt-dlp), поиск, библиотека, миксы, шеринг | `kwhale-agent-mcp` (32 MCP-тула) | `kwhale-ops`, `kwhale-api` (`user`) |
| **B. Dev / Codebase (Слой 1)** | Переносимая база знаний для локальных и облачных кодинг-моделей (контекст 128k): Rust-бэкенд (`server-rs`), Android `0.1.32+`, локальный SQLite FTS5 индексатор, авто-карты реп, трассировщик эндпоинтов, интерфейс дописывания доков и **генератор Слоя 2** | `kwhale-dev` (CLI), `kwhale-dev-mcp` (11 MCP-тулов) | `kwhale-codebase`, `kwhale-bugfix-pipeline`, `kwhale-connectors`, `kwhale-proxy`, `kwhale-docs-author` (`dev`) |

---

## Установка (полностью переносимо, только локальный git)

```bash
cd agent
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
# Опционально (доп. парсеры плейлистов):
.venv/bin/pip install -e ".[fallback]"
```

Внешние сервисы, сеть и зашитые абсолютные пути не требуются: весь Dev-контур работает офлайн поверх локального git и встроенного Python `sqlite3` (FTS5).

---

## Контур B — Dev / Codebase (`kwhale-dev` и `kwhale-dev-mcp`)

### Двухслойная модель документации
1. **Слой 1 (переносимый, живёт здесь в `agent/knowledge/` + `agent/skills/`):**
   - Подробные модульные карточки по **Rust-бэкенду (`kwhale-v3/server-rs/` + `dsp/`)** и **Android `0.1.32+` (`kwhale-android/`)**, плюс обзоры `kwhale-desktop` и `kwhale-discord`.
   - Автогенерируемые карты (`agent/knowledge/maps/`): Rust-крейты, 150+ HTTP-роутов (`Axum ↔ OpenAPI ↔ Android`), 55 таблиц SQL, модули и тесты Android, обзор Desktop/Discord.
   - Главная точка входа: [`knowledge/INDEX.md`](knowledge/INDEX.md).
2. **Слой 2 (локальный приватный оверлей инстанса, вне публичного git):**
   - Документация приватных коннекторов (`kwhale-connectors-local`), реальная инфра/Edge/GPU/ops, инциденты и ADR конкретного инстанса.
   - **Создание Слоя 2 в любом новом инстансе:**
     ```bash
     kwhale-dev init-overlay     # создаёт каркас Слоя 2 (по умолчанию ../docs или $KWHALE_OVERLAY_DIR)
     kwhale-dev overlay-status   # показывает незаполненные TODO и недокументированные коннекторы
     kwhale-dev rebuild-maps     # пересобирает авто-карты и локальный SQLite FTS5 индекс
     kwhale-dev verify           # проверяет штампы, ссылки, паритет роутов и отсутствие утечек в Слой 1
     ```

### Подключение `kwhale-dev-mcp` для локальных моделей (OpenCode / MCP)

Запускайте из корня воркспейса KWhale (без зашитых абсолютных путей):

**OpenCode (`opencode.json`):**
```json
{
  "mcp": {
    "kwhale-dev": {
      "type": "local",
      "command": ["agent/.venv/bin/kwhale-dev-mcp"],
      "environment": {
        "KWHALE_WORKSPACE_ROOT": "."
      },
      "enabled": true
    }
  }
}
```

**Универсальный MCP JSON (`mcpServers`):**
```json
{
  "mcpServers": {
    "kwhale-dev": {
      "command": "./agent/.venv/bin/kwhale-dev-mcp",
      "env": {
        "KWHALE_WORKSPACE_ROOT": "."
      }
    }
  }
}
```

---

## Контур A — User / Playlists MCP (`kwhale-agent-mcp`)

Для пользовательских задач (плейлисты, поиск, лайки, миксы, шеринг) подключается отдельный сервер `kwhale-agent-mcp`:

```json
{
  "mcpServers": {
    "kwhale-agent": {
      "command": "./agent/.venv/bin/kwhale-agent-mcp",
      "env": {
        "KWHALE_BASE_URL": "https://your-kwhale-instance.example"
      }
    }
  }
}
```

## Проверка

```bash
cd agent
.venv/bin/pytest -q
.venv/bin/kwhale-dev verify
```
