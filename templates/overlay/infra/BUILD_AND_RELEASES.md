---
verified_at: {{today}}
owns: CI workflows, local release signing, public mirror sync
breaks_if: меняются CI workflow, правила подписи APK/Flatpak или экспорт публичного зеркала
layer: local
doc_type: runbook
---

# Build & Releases (Local Instance)

> Слой 2 (приватный оверлей инстанса). Команды локальной сборки/тестов см. в Слое 1 (`agent/knowledge/rust/workspace.md`, `agent/knowledge/android/testing-release.md`).

## 1. CI и релизные конвейеры

- TODO: Укажите ваши CI workflows, правила публикации релизов (Android APK signing, Desktop Flatpak, Docker images) и политику зеркалирования.

## 2. Безопасность перед публикацией

- Никогда не коммитить `.env`, `secrets.env`, `*.jks`, `*.dump` и gitignored `kwhale-connectors-local/`.
- Перед пушем проверять документацию: `kwhale-dev verify`.
