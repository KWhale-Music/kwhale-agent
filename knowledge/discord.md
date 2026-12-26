---
verified_at: 2026-12-26 (discord dac09ae)
owns: kwhale-discord/**
breaks_if: меняются модули kwhale_discord, протокол стриминга для Lavalink или обработка кеша плейлистов
layer: public
doc_type: spec
---

# KWhale Discord Bot (`kwhale-discord`) — Обзор

Голосовой Discord-бот на Python поверх `/v1` API KWhale и Lavalink/voice.  
Автогенерируемый список модулей: [`maps/desktop-discord.md`](maps/desktop-discord.md).

## 1. Ключевые модули (`kwhale-discord/kwhale_discord/`)

| Файл | Назначение |
|---|---|
| `bot.py` + `__main__.py` | Точка входа бота, кеш плейлистов (при сбое обновления сохраняется stale timestamp + логируется ошибка — коммит `dac09ae`) |
| `kwhale.py` | HTTP-клиент к `/v1` API KWhale (авторизация, поиск, плейлисты) |
| `stream.py` | Запрос подписанных ссылок `GET /v1/tracks/{id}/stream-link?compat=1` специально для совместимости с Lavalink (коммит `8584eed`) |
| `player.py` + `player_core.py` | Очередь и воспроизведение с автоматическим fallback по ранжированным кандидатам поиска при неиграемом треке (коммит `c226137`) |
| `panel.py` | Интерактивная панель управления плеером в Discord |
| `auth_store.py` + `config.py` | Хранение пользовательских токенов и конфигурация из `.env` |
| `dave_patch.py` | Патч поддержки Discord Audio & Video E2EE (DAVE) |
| `commands/{auth,playback,playlists}.py` | Slash-команды бота |

## 2. Проверка

```bash
cd kwhale-discord
.venv/bin/pytest -q
```
Тесты (`tests/`): `test_auth_store.py`, `test_bot_cache.py`, `test_kwhale.py`, `test_player_core.py`, `test_stream.py`, `test_wavelink_player.py`.
