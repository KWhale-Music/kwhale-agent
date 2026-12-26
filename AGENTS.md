# AGENTS.md — agent (`KWhale-Music/kwhale-agent`)

## Два контура репозитория (не смешивать!)

- **User / Playlists (`kwhale_agent/{bridge,importer,mcp_server,playlists}`)**: пользовательский MCP `kwhale-agent-mcp` (32 тула) и скиллы `kwhale-ops`, `kwhale-api` (`domain: user`).
- **Dev / Codebase (`kwhale_agent/dev/`, `knowledge/`, `templates/overlay/`)**: Слой 1 переносимой документации, индексатор SQLite FTS5, генератор карт, CLI `kwhale-dev`, MCP `kwhale-dev-mcp` (11 тулов) и скиллы `kwhale-codebase`, `kwhale-bugfix-pipeline`, `kwhale-connectors`, `kwhale-proxy`, `kwhale-docs-author` (`domain: dev`).

## Главные правила

- **Публичный репозиторий (Слой 1):** строго ЗАПРЕЩЕНО коммитить приватные IP, домены инстансов, секреты, абсолютные пути хоста и детали `kwhale-connectors-local` — всё это живёт в Слое 2 (`kwhale-dev init-overlay`).
- **Проверка перед завершением задачи:**
  ```bash
  .venv/bin/pytest -q
  .venv/bin/kwhale-dev rebuild-maps
  .venv/bin/kwhale-dev verify
  ```
- **Обновление доков после правок кода:** следуй протоколу `skills/kwhale-docs-author/SKILL.md` (`kwhale-dev targets` → правка/`append`/`rebuild-maps` → `kwhale-dev verify`).

<!-- gh-ship:start -->
## Git & GitHub Workflow (обязательно для всех агентов)

- **Репозиторий:** `KWhale-Music/kwhale-agent` (`origin`).
- **Правило завершения задачи:** перед тем как считать задачу закрытой, прогнать проверки/тесты, проверить `git status`, сделать осмысленный `git commit` и `git push` в `origin` (если пользователь не попросил локальный коммит без пуша).
- **Секреты:** никогда не коммитить `.env`, `secrets.env`, ключи подписи (`*.jks`) и дампы БД (`*.dump`); на репозитории стоит `pre-push` hook.
<!-- gh-ship:end -->
