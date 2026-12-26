---
name: kwhale-bugfix-pipeline
domain: dev
description: Детерминированный пошаговый пайплайн поиска, диагностики, исправления и верификации багов или фич в KWhale (Rust backend server-rs и Android 0.1.32+). Оптимизирован под локальные модели (контекст 128k). Активировать, когда нужно найти баг, расследовать регрессию, пофиксить дефект или реализовать и проверить изменение в коде.
---

# KWhale Bugfix & Feature Verification Pipeline

Жёсткий 7-шаговый протокол, который не даёт агенту «плыть» в 94k+ строк кода, тратить контекст на чтение лишних файлов и ломать инварианты.

## Шаг 1 — Классификация и локализация (≤ 2 вызова инструментов)

Не начинай с полного `grep` по репо. Сделай **максимум 2 целевых запроса**:
1. Проверь таблицу симптомов `agent/knowledge/symptoms.md` или вызови `search_knowledge("<симптом / ошибка / фича>")`.
2. Вызови один из структурных инструментов `kwhale-dev` / `kwhale-dev-mcp`:
   - Если баг связан с HTTP-ручкой или контрактом клиент↔сервер → **`trace_endpoint("<path или ключевое слово>")`** (сразу даст Axum handler + SQL tables + OpenAPI + Android `KwhaleApi`!).
   - Если баг внутри подсистемы (стрим, плеер, виджет, replacement, рекомендации, GC) → **`map_subsystem("<name>")`** (вернёт карточку, пути кода, инварианты и точную команду теста).
   - Если известно имя класса/функции/ошибки → **`find_symbol("<Name>", repo=...)`**.

> **Стоп-правило:** убедись, что найденный путь НЕ лежит в legacy `kwhale-v3/server/app/*.py` (кроме `schema.sql`) и НЕ в `archive/`.

## Шаг 2 — Чтение минимального среза (экономия 128k контекста)

- Открой **1 профильную карточку** из `agent/knowledge/` (она ≤250 строк) и при необходимости соответствующий файл из Layer 2 (`docs/connectors-local/CONNECTORS_LOCAL.md` для приватных коннекторов).
- В исходном коде читай **только целевые функции и окружающие ±60 строк** вокруг найденных `file:line`, а не файлы по 2000+ строк целиком.

## Шаг 3 — Проверка инвариантов и гипотеза первопричины

Перед первой правкой сформулируй в 2–3 строках:
1. **Точная причина (root cause):** файл, функция, строка, какое условие/логика ошибочны.
2. **Какие инварианты затронуты** (см. `agent/knowledge/architecture.md` `INV-1..INV-7` и карточку подсистемы):
   - Rust: `unsafe_code = deny`, `assert_test_db_url` (не трогать БД `kwhale`!), `expand_artists_non_shrinking`, GC-пины, ротация refresh-токена, `Range 206`, `replacedTracks` + инвалидация stream cache.
   - Android: `HostPolicyInterceptor` single-origin, сетевой сбой НЕ разлогинивает, `Downloads` по `trackId`, `ReplacedTrackStore` (`X-Bypass-Edge: 1` 14д), `LazyKeys`, Glance `SizeMode.Exact`, cancellation-safe корутины.

## Шаг 4 — Воспроизводящий тест (Red)

- Найди ближайший юнит-тест через `find_symbol("<ключевое слово>", tests_only=True)` или по карточке подсистемы.
- Если баг не покрыт тестом — **сперва напиши минимальный тест, воспроизводящий баг**, и убедись, что он падает именно с этим симптомом.
- Для БД-тестов Rust используй строго `kwhale_test` (`KWHALE_TEST_DATABASE_URL`), никогда боевую БД `kwhale`.

## Шаг 5 — Минимальный точечный фикс (Green)

- Исправляй корневую причину, а не маскируй симптом (`unwrap_or_default()` / `catch (_: Exception) {}` запрещены, если скрывают баг!).
- Если меняется контракт `/v1` — проверь обе стороны: Rust `kwhale-api/src/dto.rs` ↔ `kwhale-android/api/openapi.yaml` ↔ `kwhale-android/core/network/...` (`RustContractTest`).
- Не трогай чужие грязные файлы в рабочем дереве, не относящиеся к твоей задаче.

## Шаг 6 — Таргетная + регрессионная проверка

Запускай с лимитом ресурсов (`CARGO_BUILD_JOBS=4`, `--max-workers=2`):
- **Rust backend:**
  ```bash
  cd kwhale-v3/server-rs
  CARGO_BUILD_JOBS=4 cargo test -p <crate> <test_filter>
  CARGO_BUILD_JOBS=4 cargo clippy -p <crate> --all-targets
  ```
- **Android `0.1.32+`:**
  ```bash
  cd kwhale-android
  ./gradlew :<module>:test --tests "*<TestClass>*" --max-workers=2
  # Для :app:
  ./gradlew :app:testDebugUnitTest --tests "*<TestClass>*" --max-workers=2
  ```
- **Agent:**
  ```bash
  cd agent && .venv/bin/pytest -q
  ```

Задача **НЕ завершена**, пока тест и компиляция/линтер реально не прошли!

## Шаг 7 — Синхронизация документации (только если изменились структура/контракт/инвариант)

1. Вызови `docs_targets_for_changes()` (`kwhale-dev targets`).
2. Если затронуты роуты/таблицы/модули/поведение — обнови указанную карточку, при новом неочевидном баге добавь запись через `docs_append_entry(kind="symptom", ...)` и прогони `docs_rebuild_maps()` + `docs_verify()`.
3. Отчитайся кратко: **причина → файл:строка → что изменено → чем проверено (точная команда и результат)**.
