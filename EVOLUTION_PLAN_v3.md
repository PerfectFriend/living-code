# 🚀 EVOLUTION PLAN v3 — Полная автономная эволюция до релиза (2026-11-02)

**Цель:** полностью автономный процесс «кодер → аудитор → художник/музыкант → продюсер → релиз» для всех 4 игровых проектов (elemental-life, elemental-life-2, cybertarot, cybertarot-full) без участия владельца между циклами. Выпуск готовых изделий (APK, ассеты, отчёты) происходит автоматически.

**Основание:** планы v1 (2026-10-23) и v2 (2026-11-02) + накопленное в Obsidian/knowledge-base + что уже работает в репозитории.

---

## Что уже работает (база для v3)

### Протокол Живого Кода — текущее состояние (02.11.2026)
- 30 заданий на `nvidia/nemotron-3-ultra-550b-a55b` (provider nvidia), minimax → HISTORICALLY_DEAD.
- Роли: 4 проектных кодера, `LV-artist` (004fdb156a82), `LV-dj-musician` (a1efc19ab826), `LV-producer` (3afe931bdf6c), `LV-inquisitor`, `LV-supervisor`, `LV-lord-of-code`, `LV-professor`, `LV-searcher`, `LV-ui-gate`, `LV-config-backup`, `LV-node-health`, и др.
- `hermes cron status`: rc=0, 29 ролей, 0 ошибок (после фикса jobов).
- Отчёты пишутся в `reports/*.md` и доставляются в топик `telegram:-1004431090317:252` через `hermes send MEDIA:` (файлом, не текстом).

### v2-контракт (уже внедрён)
- `agents/TASK_CONTRACT.md`, `agents/templates/art-task.md`, `agents/templates/snd-task.md`.
- Каталоги `tasks/` в 4 проектах. Кодер/продюсер пишут `[TRIGGER_ARTIST] <project> | tasks/art-<ts>.md` / `[TRIGGER_MUSICIAN] ...` в `journal.md`.
- Роли берут первую заявку без `[ART_DONE]`/`[SND_DONE]`, переименовывают в `.done`, отвечают в журнал.

### What Prof. + Seeker found in Obsidian / knowledge-base (конкретные находки)
| Находка | Файл | Суть | Статус в базе |
|---|---|---|---|
| A-Evolve / A-EVO-Lab | `knowledge-base/A-Evolve-Agentic-Evolution-Harness-2026.md` | 3-слойная эволюция: task-harness → evolver → meta-evolver; бенчмарки SWE-Verified, Terminal-Bench, ACEBench | Изучено, laya 1.37-1.47 |
| Self-HPO | `knowledge-base/Self-HPO-Self-Evolving-Coding-Agents-*` | arXiv 2610.22791; цикл H-step (оптимизация харнесса) ↔ P-step (политика агента); +7% resolve rate | Изучено |
| Kimi K3 Agent Swarm | `knowledge-base/Kimi-K3-Agent-Swarm-PARL-2026.md` | Горизонтальное масштабирование до 300 суб-агентов, PARL | Изучено, laya 1.36 |
| Prime Agent | `knowledge-base/Prime-Agent-Continual-*` | Самосовершенствующий RLM-арнесс | Изучено, обновлён |
| Graphify | `knowledge-base/Graphify-Code-Knowledge-Graph-2026.md`, `Graphify-MCP-Server-2026.md` | Knowledge graph кодовой базы без векторного хранилища; MCP сервер, 10 инструментов: query_graph, trace_impact, find_tests, triage_prs; 121k★, score 1.8602 | Новое, высокий приоритет |
| Spec-Kit / Spec-Driven Dev | `knowledge-base/GitHub-Spec-Kit-SDD-2026.md`, `Spec-Kit-Deep-Dive.md` | SDD: spec → plan → tasks → implement → verify | Изучено |
| Agent-Harness-Landscape | `Учебник.md` (секция ландшафт харнессов) | ECC 268k, hermes-agent 249k, graphify 122k, deer-flow 83k | Профессор, 2026-09-27 |

### Уже создано в репозитории (LivingCode/orchestration/scripts)
- `l3_critic.py` — 독립ный слой kritische проверки deliverable + criteria → вердикт `stabilen` / `regress` / `nuzhna_rabota` (уже протестирован на Project2: 593 passed).
- `scp_a2a_gateway.py` — адаптер SCP ↔ A2A для межсервисного взаимодействия агентов.
- `cycle_close.py`, `prof_graph_update.py`, `prof_pass8_graph.py` — закрытие цикла и обновление графа знаний.
- `knowledge-base/knowledge-graph.json` — 200 узлов, 195 deployed.

---

## Фаза 1 — Харнесс эволюции: Self-HPO цикл (H-step ↔ P-step)

Адаптируем архитектуру Self-HPO (арнесс + политика) под наш протокол:

- [ ] **H-step (оптимизация харнесса):** одна из ролей (предлагаю `LV-supervisor` или новая `LV-harness-opt`) раз в сутки analysiert `attempt_*.json`, `errors.log`, результаты `check_roster.py` — и правмит `jobs.json` (модели, расписания, skills, deliver) + промпты ролей. Выход: `reports/harness-opt-*.md` + коммит в `orchestration/jobs/jobs.json`.
- [ ] **P-step (политика агентов):** каждый кодер/художник/музыкант работает по текущему промпту; результат фиксируется в отчёте; 다음 слот читает предыдущий отчёт и корректирует действия.
- [ ] **Гейт перехода:** цикл считается успешным, если за сутки 0 новых `stale/unresponsive`, все 4 проектных кроны зелёные, хотя бы 1 релизный артефакт собран.

**Почему именно так:** Self-HPO показал +7% на бенчмаркахcoding-агентов; мы уже имеем разделение « харнесс (jobs.json, промпты, модели) » и « работа (кодерский цикл) ».

---

## Фаза 2 — A-Evolve: 3-слойная эволюция протокола

Реализуем архитектуру A-Evolve в нашем контексте:

- [ ] **Layer 1 — Task-harness:** `orchestration/jobs/jobs.json`, `hermes-config/config.yaml`, промпты ролей, шаблоны `agents/templates/`. Живёт в репо, versión control, коммиты через продюсера.
- [ ] **Layer 2 — Evolver:** `living_code_agent_wrapper.py` + `check_roster.py` + шедулер. Цикл: вызов модели → отчёт → проверка → коммит.
- [ ] **Layer 3 — Meta-evolver:** новая роль `LV-meta-evolver` (или расширение `LV-supervisor`) — эволюция самого кода эволюции: правит `living_code_agent_wrapper.py`, `cycle_close.py`, `l3_critic.py`, добавляет инструменты визуализации. Выход: PR в `orchestration` + ревью Лорда.
- [ ] **Механика:** каждая роль — это «политика», а `jobs.json` + промпты — «харнесс». Эволюция = изменение харнесса на основе метрик P-step.

---

## Фаза 3 — Конвейер «код → релиз» (автоматический выпуск изделий)

Сейчас кодеры пишут код, продюсер пушит, но нет формализованного релиза. Вводим:

- [ ] **Вердикт Лорда → триггер релиза:** `ВЕРДИКТ: <проект> — ГОРЯЧИЙ|ХОЛОДНЫЙ|ВЕРНУТЬ`. Только «ГОРЯЧИЙ» + все тесты зелёные → producent запускает релиз.
- [ ] **Release скрипт:** `orchestration/scripts/release_project.py` — берёт последний зелёный коммит проекта, тегирует `v<major>.<minor>.<patch>`, собирает APK (flutter gradle для Flutter-проектов, или просто копирует готовые), копирует в `~/apkexport/` с именем `<project>-vX.Y.Z-<имя>.apk`, пишет `reports/release-<project>-vX.Y.Z.md`, пушит тег.
- [ ] **APK-экспорт (уже в промпте продюсера):** шаг 6 — после пуша `find . -name '*.apk'` → `cp` в `/home/thomas/apkexport/` как `<project>-<имя>.apk`.
- [ ] **Чек-лист релиза:** код холодный, нет [СР], все 4 проекта прошли `check_roster` rc=0, ui_gate пройден для всех UI-изменений, артефакты художника/музыканта закоммичены.

---

## Фаза 4 — Визуализация процессов разработки (опционально, но важно)

По находке Профессора: Graphify (知识 граф кода без векторов, MCP-сервер, 10 инструментов). Добавляем как инструмент, не как блокер:

- [x] 2026-11-02: **Graphify установлен** — `uv tool install graphifyy` (0.9.97), скилл в `/home/thomas/.hermes/skills/graphify/`, команда `--mcp` для доступа агентов через MCP stdio. Граф собран для `elemental-life-2` (798 узлов, 1413 рёбер, 65 сообществ, 82% EXTRACTED / 18% INFERRED / 0% AMBIGUOUS, 0 токенов) в `graphify-out/` (graph.html, graph.json, GRAPH_REPORT.md). Визуализация процесса разработки — доступна.
- [ ] **Граф пульса:** `LV-graph-pulse-export` уже есть — обновлять `knowledge-base/knowledge-graph.json` после каждого цикла (professor уже это делает: 200 узлов, 195 deployed).
- [ ] **Локальный Graphify MCP:** `graphify <path> --mcp` поднимает MCP stdio-сервер — можно добавить в Hermes как локальный MCP-сервер (через `manage_connections install`) для доступа агентов к графу кода. Пока не подключал — жду вашего решения (код не уходит наружу, всё локально).
- [ ] **Визуализация не обязательна** для автономии — конвейер работает и без неё; добавляется как ускорение для владельца.

---

## Фаза 5 — Мульти-агентный рой (Kimi K3 идея)

Когда базовый конвейер стабилен (неделя+):

- [ ] **Суб-агенты по темам:** вместо одного кодера на проект — несколько узких суб-агентов (UI, тесты, backend, ассеты) по PARL-масштабированию (Kimi K3, до 300). У нас стартуем с 2-3 на проект.
- [ ] **ХUDDLE- синхронизация:** суб-агенты пишут в общий `journal.md` проекта, продюсер синтезирует релиз.
- [ ] **Оставляем на spätere итерацию** — сначала запустить одиночный конвейер.

---

## Запуск autonomeго процесса (план первого недели)

| День | Что делаем |
|---|---|
| День 1 | H-step: правят `jobs.json` + промпты под v3; P-step: все 4 кода делают по пункту плана; релиз первого проекта (тестовый). |
| День 2-3 | Добавить `l3_critic.py` в конвейер кодера (перед коммитом); скрипт `release_project.py`. |
| День 4-5 | Graphify + дашборд (опционально); проверка 0 rc=75 за сутки. |
| Неделя 2 | Мульти-агентный рой на 1-2 проектах. |

---

## Критические исправления перед запуском (из текущего состояния)

- [ ] **elemental-life и cybertarot получают rc 75** (запуски 02:17, 12:10) — смотреть `~/.hermes/cron/output/<id>/attempt_*.json`, возможно конфликт session/binding у wrapper'ов.
- [x] **Nano Banana 2 (image_gen):** **не фондируем** — Nous gateway 402 insufficient_funds, OpenRouter без кредитов, FAL_KEY нет. Художник работает через ComfyUI/image_generate фолбэк. Вернёмся к Nano Banana 2 как только появится баланс.
- [x] **Telegram 429:** второй токен **не нужен** — используем бота GOdModeCoder (уже настроен в профиле); отчёты файлом (MEDIA) уже снижают нагрузку на чат.
- [ ] **state.db WAL растёт** — офлайн-компакция только при остановленном gateway (владелец).

---

## Метрики успеха v3

- 4 проектных крона зелёные (0 rc=75, 0 stale) 3 суток подряд.
- ≥ 1 релизный тег (vX.Y.Z) с APK в `~/apkexport/` на каждый проект в неделю.
- 0 ручных вмешательств владельца между циклами (кроме компакта state.db, нужен рестарт gateway).
- knowledge-graph растёт (узлы +10% в неделю), deployed = 100%.
- Дашборд `reports/dashboard.html` обновляется после каждого релиза.

---

## Открытые вопросы владельцу

1. Кто Assert-владелец для `ВЕРДИКТ: ГОРЯЧИЙ` → автоматический релиз?

**Что значит «авто-релиз»:** когда Владыка Кода выносит `ВЕРДИКТ: <проект> — ГОРЯЧИЙ` и все тесты зелёные, система сама тегирует коммит (`vX.Y.Z`), собирает/копирует APK в `~/apkexport/`, пишет отчёт `reports/release-*.md` и пушит тег — без вашего ручного запуска. Сейчас релиз делает Продюсер вручную после подтверждения. Включаем авто-релиз? (да/нет)
