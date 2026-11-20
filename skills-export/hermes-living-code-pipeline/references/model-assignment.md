# Назначение моделей по ролям — рецепт

## 1. Замер живьём (перед любой раздачей)

Бесплатные модели умирают быстро (HTTP 410 «end of life»); `GET /v1/models` — не гарантия.
Список кандидатов брать с ЖИВОГО `GET {base}/models` провайдера, а не из локальных кэшей (`models_dev_cache.json` / `provider_models_cache.json` — мульти-провайдерные dev-кэши, протухают быстрее живого листинга): из листинга отбрасывать embedding/rerank/vision/safety-модели и модели с бан-подстрокой, chat-кандидатов мерить пробником по раундам.
Пробник: `scripts/probe_provider_models.py MODEL... [--base URL] [--rounds 3] [--max-tokens 1024]`
(ключ — `$PROVIDER_API_KEY` или из `~/.hermes/.env`).

Считать на модель:
- долю пустых `content` при HTTP 200 — reasoning-модели прячут ответ в reasoning-токены,
  при малом max_tokens отдают 200 с пустым content (щедрый лимит ≥ 1024);
- латентность по раундам (не по одному). Потолок живости для крон-ролей — ~30с на запрос: stale-guard Hermes (~60с без входящих токенов) обрывает поток, и «медленная, но отвечающая» модель для протокола мертва — такие пары заносить в HISTORICALLY_DEAD движка (assert не даст вернуть их в ALLOWED_PAIRS), а не просто убирать из пула;
- лаконичность (токены на тривиальный ответ) — экономная модель хороша на коротких вердиктах.

Сквозная проверка топ-кандидатов — самим движком Hermes:
`hermes chat -m <model> --provider <p> -q "Ответь ровно одним словом: работает"`.
Считать Duration и число tool calls: модель, тратящая 6 tool calls на одно слово,
не годится универсальным работягой, даже если формально отвечает.

## 2. Критерии раздачи

| Свойство модели (по замеру) | Кому |
|---|---|
| content всегда непуст + сильное рассуждение | генерация кода, судьи (вердикт решает судьбу цикла), длинные документы |
| ~2 с, лаконичная | короткие вердикты (продюсер, супервизор) |
| сама зовёт инструменты | поисковые/агентные роли |
| творческий тон | ночные художник/музыкант |
| отдаёт logprobs | утилиты, требующие logprobs (обычно одна модель на провайдере) |
| reasoning-тяжёлая, ответ прячется | массовые простые задачи и только с max_tokens ≥ 512 |
| служебный крон без LLM (health/sync/backup) | модель не назначать вовсе |

## 3. Куда вписывать модель (все места синхронно)

1. Обёртка роли: 3-й/4-й аргумент `living_code_agent_wrapper.py` — для no_agent-задач
   (поле крона на них не влияет).
2. Поле model/provider крона — только agent-kind задачи;
   `hermes cron edit <id> --model <m> --provider <p> --pin`.
3. `ALLOWED_PAIRS` в движке И ТА ЖЕ копия в `check_roster.py` — рассинхрон =
   ошибка «роль вне whitelist» на проверке.
4. Первичная пара и порядок NVIDIA-хвоста фолбэков в движке (DEFAULT_PAIR + сортировка хвоста).

Массовая замена по обёрткам — скриптом с явной картой «файл → модель», паттерн
`"<старая>" "<провайдер>"` → `"<новая>" "<провайдер>"`, с отчётом «ok/паттерн не найден»
по каждому файлу: файл без паттерна — сигнал, что роль зовёт движок нестандартно
(проверить руками, не молчать).

## 4. Верификация

1. `python3 -m py_compile` движка и check_roster.
2. `check_roster.py --update` → 0 ошибок, ростер перегенерирован.
3. Смоук первичной модели через движок: тривиальный вопрос, rc=0, ответ за секунды.

## 5. Пуш и зеркало

- История origin/main пересобрана: те же тексты коммитов под другими SHA — только
  `git rebase --onto origin/main <parent> main`, пуш обычный, форс запрещён.
- В коммит не идут: tmp_*/.hermes-tmp* (скретч), skills-export при дрейфе
  (локально — живые ключи, на remote заредактировано; там авторитетен remote).
- Зеркало репо на флешке — bare-клон `*.git` в корне диска (`git clone --mirror`);
  диск может смонтироваться по UUID, а не по метке — сверять по содержимому
  (SuperGuard.git, SGBackups), а не по пути.

## 6. Миграция протокола на новую пару (runbook)

Порядок шагов; рассинхрон на любом из них даёт «роль вне whitelist» или тихий старый порядок фолбэков:

0. Замер живьём (§1): latency + непустой content у топ-кандидатов, сквозная проверка через `hermes chat`. Модель с латентностью > ~30с мертва для крон-ролей (stale-guard ~60с убивает поток) — в HISTORICALLY_DEAD движка, а не просто вне пула.
1. Бэкапы живых скриптов: `cp <file> <file>.orig-<дата>` (код конвейера вне git родительского репо).
2. Движок `living_code_agent_wrapper.py`: PROTOCOL_MODEL/PROTOCOL_PROVIDER, DEFAULT_PAIR, ALLOWED_PAIRS (+пары фолбэков), FREE_POOL, порядок `_NVIDIA_PREF`; мёртвые пары — в HISTORICALLY_DEAD с причиной. Инвариант движка: `assert not (ALLOWED_PAIRS & HISTORICALLY_DEAD)` — sed-патч, попавший не в тот сет (HISTORICALLY_DEAD вместо старой модели), роняет движок AssertionError при импорте, до любого запуска; после правки обоих сетов перечитывать их глазами, не доверяя паттерну.
3. Та же копия ALLOWED_PAIRS в `check_roster.py`.
4. Обёртки: массовый sed паттерна `"<старая>" "<провайдер>"` → `"<новая>" "<провайдер>"` с отчётом ok/not-found по каждому файлу; затем `bash -n` каждой обёртки.
5. Шаблон `orchestration/hermes-config/config.yaml` — тот же токен (из него рождаются профили).
6. Реестр кронов: цикл `hermes cron edit <id> --model <m> --provider <p>` по всем id из jobs.json; затем Counter по полю model — ни один pin не должен остаться на старой модели (edit молча пропускает упавшие вызовы).
7. `rm -rf __pycache__` рядом со скриптами; `python3 -m py_compile` движка и check_roster.
8. `check_roster.py --update` → rc=0 и «0 ошибок», roster.json перегенерирован из живого jobs.json.
9. Grep-sweep: старый токен не должен остаться нигде вне `.orig-*` и HISTORICALLY_DEAD (включая сохранённые отчёты-скрипты, если они исполняются).
10. Смоук первичной модели через движок: тривиальный вопрос, rc=0, ответ за секунды.
11. Перезапуск trigger-only once-заданий: `hermes cron resume <id> --run-now` — только once-kind; recurring отказывает «re-arm is one-shot-only» (plain `resume` / `cron run`); `cron run` на paused отказывает «resume it before running». То же — для заданий, умерших в цепочке с «unknown remote outcome»/rc 75: движок такие исходы сам больше НЕ ретраит, перевзводить вручную той же командой.
12. Правка промптов/skills/deliver ролей без смены модели: `hermes cron edit <id> --prompt "$(cat <файл>)" --add-skill <s> --deliver telegram:<chat>:<topic> --failure-deliver …` — шедулер перечитывает jobs.json каждый тик, рестарт не нужен. После серии правок синхронизировать зеркало `orchestration/jobs/jobs.json` (скопировать поля prompt/skills/deliver/failure_deliver из живого реестра по id) и запушить в living-code.

Создание недостающего задания кодера проекта (проект есть в Projects/, задания нет в реестре):
- клонировать обёртку одноимённого проекта и заменить в ней: путь плана проекта, `LIVING_CODE_ROLE`, префикс отчётов, тег `[TRIGGER_AUDITOR] <project>`, NEXT_JOB_ID; реальный id задания вписать в шапку обёртки;
- `hermes cron create "<далёкий cron>" --name LV-coder-<project> --script wrappers/wrapper_<project>.sh --no-agent --model <m> --provider <p> --workdir <корень проекта> --deliver local --skill super-coder --skill test-driven-development --skill systematic-debugging --paused "<промпт роли>"`;
- `hermes cron edit <id> --schedule "<ISO-дата-время>"` — голый ISO конвертирует задание в once (`"once <iso>"` отклоняется как невалидный isoformat); затем `hermes cron resume <id> --run-now` для первого запуска.

## 7. Частичная смена модели для подмножества ролей (без миграции всего протокола)

Когда приказ касается конкретных ролей (напр. только кроны самообучения), а не всего протокола:

- `PROTOCOL_MODEL`/`DEFAULT_PAIR` НЕ трогаем — остальные роли ходят на прежней паре (их обёртки передают свою пару как want, и она остаётся первой в их цепочке).
- Новую пару добавляем в `ALLOWED_PAIRS` движка (иначе `exit(2)` до запуска), в начало `FREE_POOL` (тогда `if want in FREE_POOL: chain = [want] + …` — want становится первой) и в `_NVIDIA_PREF`; ту же пару — в `ALLOWED_PAIRS` в `check_roster.py`.
- Обёртки ТОЛЬКО целевых ролей: паттерн `"<старая>" "<провайдер>"` → `"<новая>" "<провайдер>"`, отчёт ok/not-found по каждому файлу + `bash -n`.
- Реестр: `hermes cron edit <id> --model <m> --provider <p> --pin` только по целевым id (для no_agent-джобов поле model — housekeeping, реальный маршрут — аргументы обёртки).
- Paused-джобы оживляем `hermes cron resume <id>` (recurring; для once-kind — `resume --run-now`, см. §6 п.11). После КАЖДОГО edit/resume читать поля с диска (`enabled`/`state`/`model`/`provider` в `~/.hermes/cron/jobs.json`) — echo команды и `next_run_at` в листинге могут быть stale.
- Промпты ролей со строкой «Модель: <старая>»: вычитать prompt из jobs.json в scratch-файл, заменить токен, вернуть через `hermes cron edit <id> --prompt "$(cat <файл>)"`.
- Зеркало `orchestration/jobs/jobs.json` синхронизировать по id (model/provider/prompt/workdir/…), затем `check_roster.py --update` → rc=0.
- Гейты и доказательства: `rm -rf __pycache__`; `py_compile` движка и гейта; `bash -n` обёрток; смоук движка с новой парой (тривиальный вопрос → rc=0 и фактический ответ в логе, а не в pipe); контрольный `hermes cron run <id>` хотя бы на одном лёгком джобе — «Ran now: succeeded».
