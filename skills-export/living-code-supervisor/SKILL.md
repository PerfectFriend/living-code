---
name: living-code-supervisor
description: Living Code supervisor managing cron jobs and reports
version: 1.0.0
---
# Living Code Supervisor Skill

Manages the Living Code Ecosystem supervisor system, which monitors cron jobs, analyzes telemetry, tunes the Living Code Protocol, and generates reports in Russian language only as file attachments.

## When to use
Use when you need to manage, fix, or understand the Living Code Ecosystem supervisor system, including:
- Fixing cron job wrapper script quoting issues
- Updating model preferences in living_code_agent_wrapper.py
- Migrating the model family across the whole protocol (engine, wrappers, cron registry, roster)
- Ensuring reports generate in Russian language only
- Sending reports as file attachments (MEDIA:/) not text messages
- Troubleshooting supervisor-related cron job failures

## Key Components

### 1. Living Code Supervisor Script
- File: `/home/thomas/.hermes/scripts/living-code-supervisor.py`
- Responsible for generating supervisor reports in Russian language only
- Delivers reports as file attachments ONLY via the protocol sender: `python3 /home/thomas/LivingCode/orchestration/scripts/tg_send.py "MEDIA:/path/to/report.md"` — `hermes send` is retired and silently delivers nothing
- Never sends plain text messages for reports

### 2. Cron Job Wrapper Scripts
- Files: `/home/thomas/.hermes/scripts/wrappers/wrapper_*.sh`
- Must use proper quoting to avoid `unexpected EOF while looking for matching "'` errors
- Use heredoc or single quotes for multi-line PROMPT variables
- Correct format:
  ```bash
  PROMPT="Ты Агент-Аудитор в Протоколе Живого Кода. Твоё имя и отчество — придумай сам при первом запуске и запиши в журнал.

  1. Прочитай /home/thomas/LivingCode/agents/journal.md — изучи заметки от Профессора, Искателя и Кодеров.
  2. Прочитай и обнови план аудита: /home/thomas/LivingCode/PLAN_AUDIT.md
  3. Выбери 10 пунктов из плана аудита.
  4. Выполни 10 циклов аудита проектов: проверь код, тесты, документацию. Не делай ошибок.
  5. Составь отчёт: /home/thomas/LivingCode/reports/auditor-$(date +%Y%m%d-%H%M).md
  6. Отчёт НЕ отправляй сам — движок доставляет его документом в топик 252; в конце вывода выведи строкой MEDIA:/home/thomas/LivingCode/reports/auditor-$(date +%Y%m%d-%H%M).md
  7. Оставь заметку в журнале переписке о проделанной работе, обратившись по имени к Владыке.
  8. Триггер Владыки: запиши в журнал \"[TRIGGER_LORD] lord-of-code\"."
  NEXT_JOB_ID="12aa48017088"
  MODEL="mistralai/mistral-large-4-1t-a52b"   # PROTOCOL_MODEL движка; banned-подстроки отклоняются exit(3) ДО вызова API
  PROVIDER="nvidia"
  /home/thomas/.hermes/scripts/living_code_agent_wrapper.py "$PROMPT" "$NEXT_JOB_ID" "$MODEL" "$PROVIDER"
  ```

### 3. Living Code Agent Wrapper
- File: `/home/thomas/.hermes/scripts/living_code_agent_wrapper.py`
- Fallback chain should prioritize working models:
  ```python
  FREE_POOL = (
      (PROTOCOL_MODEL, PROTOCOL_PROVIDER),               # первичная модель (замеренная живой)
  )
  # Жёсткий бан: BANNED_MODEL_SUBSTRINGS — модель с запрещённой подстрокой отклоняется
  # sys.exit(3) ДО любого вызова API, без фолбэка. Не возвращать ban-модели в пул/whitelist/обёртки.
  ALLOWED_PAIRS = frozenset({...})                    # whitelist: пара вне списка = exit(2) до запуска
  HISTORICALLY_DEAD = {("<мёртвая пара>", "<провайдер>"), ...}  # мёртвые пары + причина; инвариант: assert ALLOWED_PAIRS ∩ HISTORICALLY_DEAD = ∅
  DEFAULT_PAIR = (PROTOCOL_MODEL, PROTOCOL_PROVIDER)
  ```
- First in pool — the model the owner confirmed ALIVE by a probe whose log holds the actual answer (rc=0 alone proves nothing). Full model-migration procedure below

### 4. Report Generation
- All reports must be in Russian language only
- All reports must be sent as file attachments, never plain text
- Report filename format: `report_type_$(date '+%Y%m%d_%H%M%S').md`
- Example: `llm_keys_20260818_093345.md`

### 5. Common Fixes Applied
- Fixed wrapper_auditor.sh and wrapper_producer.sh quoting issues
- Model routing is set by owner order — live value lives in the engine's PROTOCOL_MODEL/ALLOWED_PAIRS and the cron registry, not in this skill; banned substrings are rejected with exit(3) before any API call (BANNED_MODEL_SUBSTRINGS)
- Fixed living-code-supervisor.py report generation to output Russian only
- Fixed monitor_llm_keys.sh to send reports as file attachments with Russian content
- The pool/registry model is set by owner order — check the live value in the engine's FREE_POOL and the cron registry, not in this section

## Verification Steps
1. Check cron job runs successfully: `hermes cron run <job_id>`
2. Verify report generated in Russian: `ls -l /home/thomas/.hermes/reports/ | head -5`
3. Confirm delivery went through tg_send.py and the sender printed `tg_send: ok → message_id=...`
4. Check no plain text messages are sent for reports

## Lord of Code (hourly) — проверяй свежесть триггера, а не только код

`lord_of_code.py` (pre-run script) берёт **последнюю** строку `[TRIGGER_LORD]` из журнала и всегда обходит
ПРОЕКТЫ ВСЕГО `/home/thomas/LivingCode/Projects` (аргумент `project_path` в `update_hot_cold_markers()` игнорируется).
Следствия, которые надо учитывать в прогоне:
- Если новых `[TRIGGER_LORD]` нет, задача отрабатывается холостым циклом: один и тот же триггер, один и тот же отчёт
  (шаблон ~687 байт от скрипта) и дубли `[TRIGGER_PRODUCER]` в журнале. Перед работой сверь дату триггера с датой
  последних коммитов проекта — триггер может быть старее кода.
- mtime-обход перештамповывает `# HOT`/`# COLD` по времени изменения файла, поэтому **перезаписывает решение
  Владыки о заморозке** (наблюдалось: коммит freeze `# COLD` затем перекрыт `# HOT` и закоммичен). Маркер `# HOT`
  в `PLAN.md` и `last_auditor_status: code_frozen` в `STATE.json` могут противоречить — верь git log + прогонам, а не маркеру.
- Скрипты маркировки и кроны — зона оператора; агент их не правит, только фиксирует дефект в отчёте/журнале.

## Рецепт честного вердикта Владыки (проверено)

1. `git log --pretty='%h %ad %s' --date=iso -8` + `git status --porcelain` + `git diff --stat` — что вообще лежит в горячем слое.
2. Прогнать тесты **своим** интерпретатором, снимающим вопрос «pytest не в PATH»: `pytest` этого хоста — `/home/thomas/build/bin/pytest`;
   `python3 -m pytest` из Hermes-store падает `No module named pytest` и даёт ложный вывод «тестов нет».
3. Пробники писать файлом в `~/.hermes/cache/scratch/` (проектное дерево не трогать), а НЕ через `python3 -c` — в cron
   инлайн-python и составные `for`-циклы блокируются сканером.
4. Заморозка HOT→COLD допустима только при зелёных тестах и закрытом аудите; при красном дереве — отказ + чек-лист
   кодеру, и **никакого** `[TRIGGER_PRODUCER]`.
5. Свои находки помечать классом ([СР]/[Н]) и отделять «подтверждено прогоном» от «похоже»; ложную тревогу снимать
   явно в журнале (признак сеньора — не отчёт об ошибке, а доказательство).

## Skill name collision: `hermes chat -s obsidian` роняет запуск

`~/.hermes/skills/` содержит ДВА скилла с именем `obsidian` — локальный `./obsidian` и builtin
`note-taking/obsidian`. Резолвер видит коллизию и отказывается угадывать:

    Error: Unknown skill(s): obsidian
    # точная диагностика из tools/skills_tool.skill_view:
    Ambiguous skill name 'obsidian': 2 skills match ... Refusing to guess

Рабочее имя — **полное** `note-taking/obsidian`; тела обоих файлов идентичны, различается только
frontmatter. Проверка: `hermes chat -s note-taking/obsidian -q "пинг"` против `-s obsidian`.

ГЛАВНОЕ: `hermes chat` пишет эту ошибку в **STDOUT**, а не в stderr. Если движок печатает только
`result.stderr`, причина теряется и все попытки фолбэка выглядят одинаково пустыми — выглядит как
«провайдер умер», хотя провайдер жив. Поэтому в `living_code_agent_wrapper.py` при ошибке читать
`(stderr or stdout)`, а на `Unknown skill` падать сразу (`sys.exit(2)`), не перебирая пул: следующая
модель конфигурационную ошибку не исправит.

Тот же класс ошибок — у триггера. `subprocess.Popen` отдаёт `returncode is None` (процесс ещё жив);
проверка `trigger_result.returncode == 0` печатала «Failed to trigger next job: None» даже при успешном
запуске следующего агента. Признак успеха — непустой `Popen`, а не код возврата.

## Расписания: неприменимая дата ломает И ручной запуск

`0 0 31 2 *` роняет `compute_next_run` в `cron/jobs.py` — `CroniterBadDateError` там НЕ перехвачен,
поэтому даже `hermes cron run <id>` для такого задания даёт `Ran now: failed` без объяснения.
Для trigger-only заданий (аудитор, Владыка, продюсер, Laya, ui-gate) использовать one-shot:

    {'kind': 'once', 'run_at': '2099-01-01T00:00:00+02:00', 'display': 'never — только по триггеру'}

`enabled=False` для ручного запуска тоже не годится: `hermes cron run` отвечает «resume it first».

**Но one-shot одноразов**: первый же `cron run` (триггер из обёртки) исполняет задание и
законсервирует его (`state=completed`, terminal) — все последующие `cron run` отказывают
«Cannot run: job … is completed (terminal)», цепочка живёт ровно один цикл. Путь триггера
обязан перевзводить цель: если в реестре once-job в `state=completed`/`error` или
`enabled=false` — звать `hermes cron resume <id> --run-now` (новое вхождение на ближайший
тик). Взвод без запуска — `resume <id> --at 2099-01-01T00:00:00+02:00`; голый `resume <id>`
на paused once-job — НЕ «включение»: catch-up может поставить задание на реальный прогон.
Таблица состояний и рецепт проверки на probe-job — скилл `agent-swarm-cron-operations`,
`references/once-job-trigger-lifecycle.md`.
Проверять «живой» триггер надо сравнением с PID, а не `Ran now` из stdout — для заданий с длинным
скриптом он показывает итог по прошествии минут.

## Ошибки, маскируемые провайдером

Перед выводом «виноват провайдер» проверить руками ровно ту команду, что строит движок:
`hermes chat -m <model> --provider <p> -s <skill> -q "Скажи ровно: ПИНГ"`. Пустой stderr при
живом провайдере = ошибка уходит в stdout (см. выше) либо тестовое окружение наследует
`LIVING_CODE_AGENT_TIMEOUT` в дочерний `hermes cron run` (отсюда массовые таймауты по 100 s) —
запускать с `env -u LIVING_CODE_AGENT_TIMEOUT`.

## Миграция модели протокола (движок → обёртки → реестр)

Приказ владельца меняет модель сразу ВСЕХ ролей — правки рассыпаны по всему пути, частичное
применение даёт смесь моделей в цепочке. Полный проход по порядку:

1. Движок `scripts/living_code_agent_wrapper.py`: `FREE_POOL` (первичная + живые фолбэки),
   `DEFAULT_PAIR`, whitelist `ALLOWED_PAIRS` — пара вне whitelist = `sys.exit(2)` ДО запуска.
   Пару с HTTP 410 (end-of-life) из пула вычистить: мёртвое звено жжёт бюджет слота.
2. Обёртки: механический `sed -i 's/<старая>/<новая>/g' wrapper_*.sh`, затем подчистить
   устаревшие комментарии в шапках; после правки — `for f in wrapper_*.sh; do bash -n "$f"; done`.
3. CI-гейт `check_roster.py`: его `ALLOWED_PAIRS` должен совпадать с движковым, иначе гейт
   краснеет на живой конфигурации.
4. Реестр кронов: цикл `hermes cron edit <id> --model M --provider P --pin` по всем id из jobs.json.
   Скан на запрещённую подстроку — ТОЛЬКО по активным полям маршрутизации (job.model, ключи `model:`
   в конфигах, аргументы движка), а не сырым grep по файлу: константа бана (BANNED_MODEL_SUBSTRINGS),
   блок HISTORICALLY_DEAD, комментарии и исторические model_snapshot/last_error легитимно содержат
   токен — сырой grep даёт ложные срабатывания на самом определении бана.
   Новый крон: `hermes cron create "<cron-expr>" --name <N> --no-agent --script <path> --model M --provider nvidia --pin --workdir <dir> --deliver local "<промпт ПОЗИЦИОННО>"` — отдельного флага --prompt нет.
5. Снимок: `python3 check_roster.py --update` (roster.json генерируется из живого реестра),
   затем прогон гейта обязан выйти rc=0. После ЛЮБОГО изменения live jobs.json — дописать джоб в
   зеркало `orchestration/jobs/jobs.json` и прогнать `--update`; иначе ростер расходится с диском.
6. Смоук движка: `LIVING_CODE_CRON_BUDGET=600 timeout 500 python3 living_code_agent_wrapper.py
   "Ответь ровно одним словом: готов" None M P > ~/.hermes/cache/scratch/engine_smoke.log 2>&1` —
   доказательство успеха: строка `Success with Hermes!` и фактический ответ В ФАЙЛЕ (любой
   хвостовой фильтре в пайпе съедает строку ответа, проба «молчит»).
7. `rm -rf __pycache__` + `py_compile` — в старых .pyc остаются строки прежней модели.
8. Глобальный конфиг Hermes (`moa`, `fallback_providers`) — через `hermes config set`; прямую
   правку файла агенту отказывает guard. Мёртвые пары из фолбэков конфига вычистить.
   Коммит прохода — в репозиторий `orchestration` (remote origin).

Актуальный runbook миграции (11 шагов: бэкапы → движок incl. HISTORICALLY_DEAD-инвариант → check_roster → обёртки → шаблон `orchestration/hermes-config/config.yaml` → реестр кронов → py_compile → roster → grep-sweep → смоук → re-arm `resume --run-now`, incl. ручной перевзвод умерших с rc 75/unknown outcome, + live-правка промптов/skills/deliver через `hermes cron edit` с синхронизацией зеркала jobs.json) — в скилле `hermes-living-code-pipeline`, `references/model-assignment.md` §6. Там же §1: замер латентности по раундам — модель медленнее stale-guard (~60с) мертва для протокола независимо от HTTP 200.

## Локальная модель через custom-провайдер (llama.cpp) — привязка ролей протокола

- Локальный провайдер заводится как **alias** в `model.aliases` (`model` + `provider: custom` + `base_url`); вызывать — ТОЛЬКО парой `--model <alias> --provider custom`. Голый `-m <alias>` без `--provider` зависает: base_url живёт внутри alias, а явный `--provider custom` без него резолвится в общий custom без адреса.
- llama-server поднимай с флагом `--alias <имя-модели>`: без него `/v1/models` отдаёт полный путь к .gguf, hermes сверяет запрошенное имя с этим списком и отвечает HTTP 400 «not a valid model ID».
- Движок сравнивает имя модели в usage-ресипте с запрошенным (model-substitution guard) — alias, резолвящийся в имя файла, роняет эту проверку; держи рядом с guard карту alias → резолвнутое имя и принимай оба варианта.
- `hermes cron edit <id> --prompt file:<path>` сохраняет строку «file:...» буквально — содержимое промпта передавай инлайн аргументом.
- Смоук движка с `LIVING_CODE_CRON_BUDGET` ниже порога ~150 с движок честно отрезает сразу («Бюджет исчерпан») — для смоука ставь бюджет 600+.
- Массовый re-pin ролей на локалку, полный проход по порядку: (1) agent-джобы — `hermes cron edit <id> --model <alias> --provider custom --pin`; (2) script-джобы — модель зашита аргументами вызова движка внутри `wrapper_*.sh` (правь обе формы: `"M" "P"` в аргументах и `MODEL=`/`PROVIDER=`), затем `bash -n` по всем врапперам; (3) `ALLOWED_PAIRS` и в движке, и в `check_roster.py` должны содержать новую пару, иначе гейт краснеет «вне белого списка»; (4) `check_roster.py --update`, синхронизируй зеркало `orchestration/jobs/jobs.json`, коммить и пушь в оба remote. Аудит-цепочку (supervisor, inquisitor, critic, auditor, lord, ui-gate, producer) держи на облачной PROTOCOL_MODEL — локальная 4B не выносит глубокий аудит.
- Один инференс на локалку за раз: один процесс llama-server и одна GPU, parallel запросы встают в его in-memory очередь — роли на локалке не должны дёргать её одновременно.

### HTTP 429 — экспоненциальный backoff перед фолбэком

При HTTP 429 (квота модели исчерпана) движок не перепрыгивает к следующей модели мгновенно — это усиливает нагрузку на фолбэк-провайдеров и может привести к каскадному исчерпанию квот. В `living_code_agent_wrapper.py` добавлен экспоненциальный backoff:

```python
backoff_s = min(60, 2 ** attempt)
time.sleep(backoff_s)
```

Backoff применяется перед переходом к следующей модели в фолбэк-цепочке. Квота помечается исчерпанной через `mark_quota_exhausted(m, combined)` и не используется повторно до сброса.

### Компакция state.db (2.5 ГБ+)

`state.db` разрастается из-за дублирующихся копий сообщений и индекса инструментов в старом layout. Компакция возможна только при остановленном gateway (блокировка на state.db):

```bash
# 1. Остановить gateway
systemctl stop hermes-gateway  # или pkill -f "hermes.*gateway"

# 2. Компактовать
hermes sessions optimize-storage --yes

# 3. Перезапустить gateway
systemctl start hermes-gateway  # или nohup hermes gateway start &
```

Готовый скрипт: `orchestration/scripts/compact_state_db.sh` (обёртка с остановкой/запуском gateway) и `compact_state_db.py` (Python-обёртка с подтверждением и отчётом об освобождённом месте).

### Архивация FROZEN-проектов в CompleteProjects/

Завершённый (FROZEN) проект переносится из `Projects/` в `CompleteProjects/` функцией `migrate_to_complete_projects(proj)` в `orchestration/scripts/release_project.py`:

1. Проверяет существование проекта в `Projects/`
2. Создаёт `CompleteProjects/` при необходимости
3. Перемещает всю директорию проекта (включая `.git`, историю коммитов, теги) в архив
4. Создаёт маркерный файл `FROZEN_AT.md` с датой и причиной замораживания
5. Интегрирован как шаг 8 в `release_project()` после доставки отчёта в топик 252

### Обновление orchestrator_state.json

`state/orchestrator_state.json` не обновлялся с августа 2026 (`cycle=1`, `git_commits=0`). Обновлять при каждом цикле эволюции:
- `last_updated` — текущая дата
- `git_commits` — количество коммитов в репозитории
- `errors` — актуальные известные дефекты
- Модель протокола — primary + fallback

### Перевзвод завершённых cron-заданий

Once-задание после первого прогона консервируется (`state=completed`, terminal) — все последующие `cron run` отказывают «Cannot run: job … is completed (terminal)». Перевзвод:

```bash
hermes -p default cron resume <job_id> --run-now
```

ID задач берутся из `orchestration/jobs/jobs.json`. Взвод без запуска — `resume <id> --at 2099-01-01T00:00:00+02:00`. Голый `resume <id>` на paused once-job — не «включение»: catch-up может поставить задание на реальный прогон.

## Слой гейтов протокола (прогонять после любой правки протокола)

- `orchestration/tests/protocol_benchmark.py` — held-out benchmark протокола (LC-EVAL); обязан быть зелёным после ЛЮБОЙ правки. Детерминированность: волатильные входы (хвост живого журнала) — только INFO, никогда fail.
- `orchestration/scripts/release_gate.py` — L2-гейт приёмки (py_compile + bash -n + check_roster + guard selftest + kg_validate); уже в чек-листе release_project.py.
- `orchestration/tests/test_admission_gate.py` — null/liar-тесты admission-гейта; при правке evidence_gate.py прогонять обязательно.
- Правило N=0: гейт со счётчиком проверенных артефактов обязан падать при нуле (N=0 ⇒ не проверено) — зашито в evidence_gate.py и check_roster.py.
- `scripts/guard_action.py` — human-гейт ТОЛЬКО на линии разлома: push-protected, delete, model-change, ban-edit, cron-disable; остальное — постфактум-аудит. Пуш репо протокола — через `scripts/git_push_guarded.sh`.
- `scripts/condition_snapshot.py snapshot` — после каждой принятой правки протокола; `check` = STALE при расхождении. Снимок хеширует только стабильные поля: hermes перезаписывает таймстемпы в jobs.json при каждом list/run, сырой хеш файла протухал бы сам по себе.
- Инвентарь всех гейтов и команды: `references/protocol-gates.md`.

## Troubleshooting
- If seeing "unexpected EOF while looking for matching '": Fix wrapper script quoting
- If seeing HTTP 404 errors: Verify model name in living_code_agent_wrapper.py fallback chain
- If seeing "has no model configured": Ensure cron job has --model and --provider set
- If reports are English: Check report generation script for Russian language output
- If reports are text not files: Verify hermes send uses "MEDIA:" prefix

## References
- Living Code Ecosystem documentation: /home/thomas/LivingCode/
- Scripts location: /home/thomas/.hermes/scripts/
- Wrappers location: /home/thomas/.hermes/scripts/wrappers/
- Reports location: /home/thomas/.hermes/reports/
- state.db compaction: orchestration/scripts/compact_state_db.py, compact_state_db.sh
- CompleteProjects migration: orchestration/scripts/release_project.py (migrate_to_complete_projects)
- Cron re-arming: hermes -p default cron resume <id> --run-now