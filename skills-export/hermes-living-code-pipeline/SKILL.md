---
name: hermes-living-code-pipeline
description: Manages Living Code pipeline with fallbacks and voice.
version: 1.3.0
author: thomas
license: MIT
metadata:
  hermes:
    tags: [living-code, cron, model-assignment, orchestration]
    related_skills: [hermes-agent, agent-swarm-cron-operations]
---

# Hermes Living Code Pipeline Skill

Manages the Living Code Protocol pipeline with automatic fallback models, voice configuration, and agent triggering.

## When to Use

Use when you need to:
- Configure cron jobs for Living Code agents (coder, auditor, lord, producer) with fallback model chains
- Set up automatic triggering between agents without timeout delays
- Configure Russian male voice for TTS output
- Ensure pipeline continuity despite model provider failures

## Setup Steps

1. **Configure TTS for Russian male voice**
   ```bash
   hermes config set tts.provider piper
   hermes config set tts.piper.voice ru_RU-ruslan-medium
   ```

2. **Install required TTS engine**
   ```bash
   pip install piper-tts
   python3 -m piper.download_voices ru_RU-ruslan-medium
   ```

3. **Set default model for fallback chain** to the currently measured-live pair — замер обязателен, листинг провайдера живость не гарантирует (`references/model-assignment.md` §1–2):
   ```bash
   hermes config set model.default <measured-live-model>
   ```

4. **Create wrapper scripts** (see references/living_code_wrapper_template.sh)
   - Place in `~/.hermes/scripts/wrappers/`
   - Each wrapper handles:
     - Model fallback chain (Super → Ultra → Ollama → Lemonade)
     - Agent triggering via cron job IDs
     - Journal reading for project determination (Producer)

5. **Configure cron jobs with wrappers**
   Example for SuperGuard coder:
   ```bash
   hermes cron edit <job_id> \
     --script wrappers/wrapper_superguard.sh \
     --model nvidia/nemotron-3-super-120b-a3b \
     --provider nvidia \
     --no-agent
   ```

   Repeat for other agents with appropriate wrapper scripts and model/provider.

6. **Verify pipeline**
   - Check journal for trigger entries: `[TRIGGER_AUDITOR]`, `[TRIGGER_LORD]`, `[TRIGGER_PRODUCER]`
   - Ensure reports are generated and sent via Telegram
   - Monitor cron execution for seamless transitions

## Pitfalls & Troubleshooting

- **Voice not changing**: Ensure `piper` provider is selected and voice package downloaded.
- **Model fallback not triggering**: Check that wrapper script includes fallback chain and error handling.
- **Cron job fails with "no model configured"**: Verify both `model` and `provider` fields are set on the cron job (not relying solely on config default).
- **Agent not triggering next**: Confirm wrapper script calls `hermes cron run <next_job_id>` on success — and re-arms once-kind targets: `cron run` on a once-job works exactly once before the job seals itself (`state=completed`, terminal), so the engine must fall back to `hermes cron resume <id> --run-now` when the registry shows the target terminal or disabled. Границы re-arm: `resume --run-now` применим ТОЛЬКО к once-kind — recurring отказывает «re-arm is one-shot-only» (тогда plain `resume` или `cron run`); `cron run` на paused/disabled-задании отказывает «resume it before running». Runbook миграции модели и создания недостающего задания кодера — `references/model-assignment.md` §6. State table and probe recipe: skill `agent-swarm-cron-operations`, `references/once-job-trigger-lifecycle.md`.
- **Journal parsing fails**: Wrapper uses `grep -o '\[TRIGGER_LORD\] [a-zA-Z0-9-]*'` – ensure journal format matches.

## Триггеры Владыки — парсинг журнала (уроки 29 сен 2026, `lord_of_code.py`)

- **Триггер = только ОТДЕЛЬНАЯ строка** `[TRIGGER_LORD] project` (регекс с `^…$` и MULTILINE). Поиск
  подстроки по всему журналу ловит УПОМИНАНИЯ маркера в прозе — включая записи самого Владыки
  («последний [TRIGGER_LORD] — от 24.09») → проект `—` → поток отчётов-заглушек. Запись роли
  отравляет парсер той же роли (self-poisoning): цитируя маркер в отчёте, не оставляй его один на строке.
- **Триггер потребляется вердиктом**: искать только ПОСЛЕ последнего заголовка вердикта Владыки
  (`^#{1,3}\s*\[.*\]\s*Lord of Code`). Иначе последний живой триггер «переоткрывается» каждый час.
- **`[TRIGGER_PRODUCER]` ставит Владыка после фактической заморозки**, не скрипт-обёртка: авто-запись
  каждый час дала ~14 дублей при нуле заморозок.
- **Холостой проход ничего не пишет**: ни отчёта-заглушки, ни журнальной строки, ни маркеров.
- **Обход маркеров обязан брать корень параметром** (`update_hot_cold_markers(…, projects_root=…)`):
  захардкоженный `/home/thomas/LivingCode/Projects` при вызове из теста правит живое дерево
  (вписал `# HOT` в `generated_plugins.cmake` проекта elemental-life-2 — вставка откатывалась).
  Проверка изоляции: sha256 всех файлов `Projects/` до/после прогона тестов.
- **`orchestration/` в `.gitignore` с первой строки** — код конвейера вне git и без бэкапов.
  Перед правкой живого скрипта делать `.orig-<дата>` + патч: откат = `cp .orig-… script.py`.
- py_compile зелёный ≠ имена резолвятся: он не проверяет имена внутри функций. После правки Python читать lint-диагностику инструмента правки — пропавший `import re` в парсере всплыл бы рантайм-NameError при первом же прогоне, хотя компиляция прошла.
- Тесты конвейера: `pytest orchestration/tests/ -q` (venv-питон `/home/thomas/build/bin/pytest`).

## Карта назначений моделей по ролям

- Модель роли живёт в ПЯТИ местах синхронно: 3-й/4-й аргумент `living_code_agent_wrapper.py` в обёртке (no_agent-задачи), поле model/provider крона — действует ТОЛЬКО для agent-kind задач, белый список ALLOWED_PAIRS — своя копия и в движке, и в check_roster.py, FREE_POOL движка («want» становится первой моделью фолбэк-цепочки только при (model, provider) ∈ FREE_POOL — если модель есть лишь в ALLOWED_PAIRS, движок молча идёт по старому порядку и дописывает want последним), и шаблон `orchestration/hermes-config/config.yaml` — из него порождаются новые профили, забытый там токен = они стартуют на мёртвой модели. Рассинхрон копий = «роль вне whitelist», потерянный приоритет или тихий вызов старой модели.
- Перед раздачей — замер живьём: бесплатные модели умирают (HTTP 410 EOL), а HTTP 200 ≠ ответ — reasoning-модели при малом max_tokens возвращают пустой content. Пробовать с max_tokens ≥ 1024, считать content и долю пустых, не статус. Модель, тратящая 6 tool calls на одно слово, — не универсальный работяга. Второй механизм пустого content — текст уходит в reasoning_content: у NVIDIA nemotron-3.5-family гасить thinking (`chat_template_kwargs: {"thinking": false}`) — тогда ответ в content за ~1 с; финальный content проверять ещё и через реальный путь исполнения (`hermes chat -m <m> --provider <p>`), не только сырым API — reasoning-хвост движок не читает.
- Локальная пара (custom base_url, напр. llama.cpp+Vulkan на 127.0.0.1) регистрируется в ДВУХ местах движка одновременно: `ALLOWED_PAIRS` (иначе роль отклоняется «пара запрещена») И `FREE_POOL` (иначе want не становится первой в фолбэк-цепочке и движок молча идёт по старому порядку). Провайдер в паре обязан совпадать с провайдером алиаса (`custom`), иначе запрос уходит на дефолтный провайдер и пара не совпадёт. Подтверждать фактический запуск по receipt в `orchestration/logs/inference/attempt_*.json` (поля model/provider), а не по заголовку отчёта — отчёт может рапортовать другую модель из пула.
- Таймаут попытки для локального провайдера: `PROVIDER_TIMEOUTS` в движке для неизвестных провайдеров дефолтит в 600 с — локальный кодер (~25 tok/s) при дефолтном таймауте умирает ДО записи отчёта (внешний rc=124). Правило: для `provider: custom` в `PROVIDER_TIMEOUTS` ставить таймаут строго больше слота роли (3300 с при слоте 2700 с), а внешний `timeout` раннера — ещё примерно на 300 с больше (3600).
- Последовательный прогон ролей без конкуренции локальных моделей за VRAM: раннер с flock (`orchestration/scripts/run_lv_chain.sh`), роли по одной, каждая — `living_code_agent_wrapper.py "<промпт>" "" <model> <provider>`, лог в /tmp. Не запускать несколько ролей параллельно на одном iGPU.
- Критерии раздачи: вердикты → самая надёжная и лаконичная; поиск → модель, сама зовущая инструменты; кодеры и судьи → сильнейшее рассуждение (вердикт решает судьбу цикла); творческие → творческий профиль; logprobs-утилита → единственная модель провайдера с logprobs. Служебные no_agent-кроны (health/sync/backup) LLM не зовут — им модель не нужна.
- Перепин agent-крона: `hermes cron edit <id> --model <m> --provider <p> --pin`.
- Верификация после раздачи: py_compile движка и check_roster → `check_roster.py --update` (0 ошибок) → смоук первичной модели через движок (тривиальный вопрос, rc=0).
- Прогон «по старой цепочке» ≠ патч не встал: процесс, стартовавший до записи файла, держит старый код до своего конца (cron `last=` — это финиш, не старт). Сравнивать время старта прогона с mtime правленого файла, а не перепатчивать уже вставший патч.
- Искатель: X.com и прочие соцресурсы — ВСЕГДА через скилл agent-reach (вшито в `wrapper_searcher.sh`, приказ в `prompts/searcher.txt`); блок про «каналы, закрытые по логину» не возвращать и не смягчать — это прямой приказ владельца; X закрыт, пока cookies не заведены в `~/.agent-reach/`.
- Пуш orchestration — только ребейзом на origin/main (история пересобрана: те же тексты под другими SHA; форс запрещён): `git rebase --onto origin/main <parent-моего-коммита> main && git push origin main`. Перед ребейзом — бэкап-ветка (`git branch backup-<тег> <мой-коммит>`); после — сверить `git log --oneline origin/main..main` НЕ пуст: rebase может молча выбросить коммит как «empty» (содержимое уже в upstream) — тогда восстановить через `git cherry-pick <sha>` из бэкап-ветки. При грязном дереве (мусор машины tmp_*/маркеры) — `git pull --rebase --autostash origin main && git push origin main`: чистый `--rebase` откажет на unstaged-изменениях. Пушить с `GIT_TERMINAL_PROMPT=0`: без tty git висит до таймаута, ожидая Username, когда keychain разлогинен; отказ пуша ≠ потеря коммита — повтор после восстановления доступа.
- Зеркало на флешку: ПЕРЕД fetch проверить монтировку (`ls /run/media/thomas/`) — стики простаивают и сами отмонтируются; перемонтировка `udisksctl mount -b /dev/<partition>`, затем `git --git-dir=<флеш>/living-code.git fetch <repo> '+refs/heads/*:refs/heads/*'` и сверка SHA == origin. Незамонтированная флешка — не ошибка пуша: GitHub и локальный коммит живут сами, зеркало догоняет после ремоунта.
- Команда, вставшая в ожидании аппрува владельца и упавшая по таймауту, не перезапускается и не добивается тем же исходом через другой инструмент (patch/write_file/execute_code) — обход молчаливого блока раздражает владельца; зафиксировать открытый пункт и идти дальше. Перед `git add -A` сверить `git status --short`: tmp_*/.hermes-tmp* в коммит не идут (если попали — `git reset --soft HEAD~1`, `git reset -q HEAD -- 'scripts/tmp_*'`, перекоммит). Дрейф вне своих файлов в `git diff origin/main main --stat` в коммит не включать: в skills-export локально лежат живые ключи, на remote они заредактированы — там авторитетен remote.
- Рецепт замера и критерии-таблица: `references/model-assignment.md`; пробник: `scripts/probe_provider_models.py`.

## References

- `references/model-assignment.md` – рецепт замера, раздачи и миграции моделей по ролям (§6 — runbook миграции протокола на новую пару и создания недостающего задания кодера)
- `references/living_code_wrapper_template.sh` – Base wrapper script for agents
- `references/model_fallback_chain.yaml` – Ordered fallback model/provider list
- `references/cron_job_ids.md` – Mapping of agent names to cron job IDs

## Видимость ролей — отчёты в Telegram-топики (с 23 окт 2026)

- «Почему я не вижу отчётов X» — первым делом поле `deliver` задачи в jobs.json: у всех кодерных задач стояло `'local'`, вывод умирал в last_output, и движок тут не виноват. Адресный топик — конфигурация доставки, не свойство движка.
- Паттерн адресной доставки ролью: движок (`living_code_agent_wrapper.py`, `deliver_role_digest()`) после успеха шлёт хвост вывода модели — включатель живёт в обёртке роли (`export LIVING_CODE_TELEGRAM=telegram:<chat>:<topic>` + `LIVING_CODE_ROLE=<метка>`); хвост резать до ~3500 симв. (лимит Telegram 4096 — заголовок и запас); send — fail-soft: неуспех доставки не валил забег.
- Обёртка без env-включателя = движок молчит: правка движка без правки всех обёрток кодеров не даёт ни одного сообщения. Список обёрток брать из jobs.json (script-путь задачи), не из каталога wrappers.
- Межролевой контракт = машиночитаемая строка-маркер, не проза: парсер промоушена искал в отчёте Владыки русские «горяч/холодн», а отчёт писал «hot/cold» по-английски → вечное «неясно» → промоушен не двигался. Решения, от которых зависит следующий шаг конвейера, писать детерминированной строкой `ВЕРДИКТ: <проект> — ГОРЯЧИЙ|ХОЛОДНЫЙ|ВЕРНУТЬ` (скрипт приписывает её при заморозке; промпт требует её в отчёт при возврате), а парсер читает строку ВЕРДИКТ первой и лишь потом фолбэк на ключевые слова.
- Доставка из крона: `hermes send` в cron-профиле может остаться без токена (`TELEGRAM_BOT_TOKEN` живёт в окружении профиля) — интерактивный успех не доказывает кроновый. Delivery-код обязан проверять rc и «sent», при отсутствии токена падать на Bot API напрямую. Шлюз нельзя перезапустить изнутри своего процесса (`hermes gateway restart`/`stop`/SIGTERM гасят дочерние) — использовать обход через inline curl: `curl -s -X POST "https://api.telegram.org/bot<токен_бота>/sendDocument" -F chat_id=<чат> -F message_thread_id=<топик> -F caption=<подпись> -F document="@<путь>"`, токен брать из .env целевого профиля во время выполнения, никогда не печатать.
- Отправка отчёта ролями идёт через бота GodModeCoder (профиль thomas), а не Cathedral — профиль определяет идентичность отправителя, проверять один раз за сессию через `GET /getMe` по каждому кандидату токена (ответ username/first_name показывает, чей бот).

## Тёплый сервис Laya (production-путь, с 27 сен 2026)

- Роли ходят в `laya_bridge.py`, а тот — в **тёплый сервис** `laya_service.py` (systemd `laya-warm`, порт 8731).
  Холодный запуск 6.9 с → тёплый `ui_gate` 0.36 с, `verdict` 0.19 с, `score` 10 строк 0.71 с.
- Политика памяти: модель живёт в RAM, при простое > 2 ч выгружается (~1.2 ГБ назад ОС), следующий
  вызов поднимает её лениво (0.5 с из page cache). Сторож `memory_guard.py` снимает модель досрочно,
  если у узла кончается RAM.
- Мост падает обратно на локальный путь, если сервис не поднят; `--no-service`/`LAYA_WARM=0` — принудительно локально.
  **Внутри сервиса вложенный вызов обязан идти с `--no-service`**: иначе мост уходит по HTTP обратно
  в сервис и ждёт сам себя на локе (признак: GET отвечает мгновенно, любой POST висит, счётчик вызовов не растёт).
- Замеры, API, грабли: `orchestration/LAYA_WARM_SERVICE.md`; память узла — `orchestration/ORCHESTRATION_MEMORY.md`.

## UI Gate — контракт-вопросы (Фаза 2, с 29 сен 2026)

- `ui_gate` содержит 8 вопросов: 5 score-осей + 3 noul (genericen, skryt_workflow, ship).
  Гейт: PASS = все оси ≥ 1.0 И ship < 0.5 И контракт-вопросы < 0.5; иначе HOLD + violations.
- Тест 3 кейсов (29 сен): генеричный dashboard → HOLD (genericen 0.93 ✓); продуктовый UI
  СуперГард → HOLD только по genericen 0.76 (skryt_workflow 0.008 ✓, но noul-верботика
  модели читает описание как «работа нужна»); сломанный UI → contract PASS, словлен
  через ship 0.86 (спасает общий гейт pass=false).
- **Грабли**: (1) noul-формулировки о СОСТОЯНИИ («мог бы принадлежать любому продукту?»)
  сатурируются у описательного текста — потому гейт всегда опирается И на score-оси,
  И на ship; (2) тёплый сервис исполняет код из памяти при старте — после правки
  laya_bridge нужен рестарт laya-warm (systemctl --user restart laya-warm), иначе
  контракт-вопросы молча не попадают в ответ (answers без новых ключей — маркер).

## Эволюция промптов по паспортам Agency (Фаза 5, с 29 сен 2026)

- Владыка: качественные гейты между фазами (заморозка только при тесты ✓ И нет [СР] И
  laya-verdict.stabilen=true), max-retry 2 → эскалация оператору.
- Аудитор: severity-классы 🔴/🟡/💭, one review complete feedback, be specific + explain
  why, suggest don't demand, praise good code, laya-триаж маршрутизирует находки.
- Искатель/Профессор: шаг agency_router при незнакомой задаче (search → load <slug>).
- Промпты живут в jobs.json (поле prompt задач); правка — редактированием jobs.json,
  планировщик перечитывает его каждый тик (без рестарта). Nemotron-упоминания вычищены.
- Живые поля задания без рестарта шедулера: `hermes cron edit <id> --prompt … --add-skill … --deliver … --failure-deliver …` (подробно — `references/model-assignment.md` §6 п.12); после правок синхронизировать зеркало `orchestration/jobs/jobs.json` и пушить.

## Медиаслой v2 — заявки файлом (с 02 ноя 2026)

- Канонический контракт — `/home/thomas/LivingCode/agents/TASK_CONTRACT.md`; шаблоны `agents/templates/art-task.md`, `snd-task.md`; каталоги заявок `Projects/<project>/tasks/` (README внутри).
- Продюсер при «код холодный» создаёт `tasks/art-<ts>.md` + `tasks/snd-<ts>.md` по шаблонам и пишет в журнал `[TRIGGER_ARTIST] <project> | tasks/art-….md` / `[TRIGGER_MUSICIAN] <project> | tasks/snd-….md`. Старый формат (проза после маркера, без файла) — поддерживаемый фолбэк.
- Художник/музыкант берут свежайшую заявку без ответа, исполняют, переименовывают её в `.done` и отвечают в журнал детерминированной строкой `[ART_DONE] <project> | <артефакт> | <что сделано>` / `[SND_DONE] …` — кодер видит готовность в своём цикле.
- Гейты качества обязательны: UI/графика — `ui_gate` тёплого сервиса (:8731) по СКРИНШОТУ, а не по текстовому описанию (урок VISTA); аудио — ffmpeg ebur128 (музыка −14 LUFS, речь −16 LUFS), без клиппинга, длительность в допуске заявки; генераций максимум 3, далее лучший вариант + примечание в отчёте.
- Артефакты — в `Projects/<project>/assets/` (+ `assets/sounds/`), коммитит их кодер в своём цикле. Доставка отчётов ролей — поле deliver задания (`telegram:<chat>:<topic>`), задаётся через `hermes cron edit <id> --deliver … --failure-deliver …`.
- Генерация графики: primary — tool `image_generate` (`image_gen.provider: nous` + `image_gen.model: fal-ai/nano-banana-2`; при HTTP 402 — не хватает баланса Nous Portal, тогда фолбэк на локальный ComfyUI :8188; альтернатива на OpenRouter — `image_gen.provider: openrouter` + `image_gen.openrouter.model: google/gemini-nano-banana-2.1`). Провайдеры/402-семантика/каталог — `hermes-agent` → `references/configuration.md`, раздел Image generation. Аудио: XTTS v2 :8731, piper ru_RU-ruslan-medium, ACE-Step на iGPU.

## Laya Bridge — внешний судья (с 26 сен 2026)

- `~/LivingCode/orchestration/scripts/laya_bridge.py`: режимы ui_gate (5 осей осмысленности UI + ship_decision), triage, verdict, score (--state-context), raw. Запускать ТОЛЬКО питоном venv laya.
- **НЕ входит в контекст Hermes** (агенты 64к+, Laya принимает ≤8к): bridge режет head+tail до 4000 симв., назад летит компактный JSON-вердикт.
- noul-формулировки-одобрения («стоит ли пропускать/заниматься?») сатурируются в yes и ненадёжны — надёжна только семантика «стоит ли доработать?» (порог 0.5).
- Одинаковые вопросы в батче дают одинаковые ответы — построчный скоринг (строка = state); score требует контекста в state (--state-context).
- venv: ~/LivingCode/venvs/laya (torch 2.14.0+cpu, laya 0.3.20); чекпоинт: ~/LivingCode/models/laya-multilingual (647M, RU вкл.). Восстановление и уроки валидации: ~/LivingCode/orchestration/LAYA.md.
- **Карта интеграции в рой (27 сен)**: Владыка (lord_of_code.py — laya-вердикт по hot-коду, деградация без падения), Аудитор (wrapper_auditor.sh шаг 5 — triage+ui_gate), Искатель (LV-searcher шаг 6 — score топиков), Профессор (LV-professor шаг 3 — приоритизация 🔴-тем), Инквизитор (LV-inquisitor шаг 3 — triage проблем). living_code_agent_wrapper.py восстановлен в ~/.hermes/scripts (был утерян — wrapper_auditor падал).
- **Структура репо**: ~/LivingCode — родитель (пуш только в PerfectFriend/GodModeCoder, CLI-доступ закрыт — браузерный workflow); ~/LivingCode/orchestration — клон DarkPushkin/living-code, пушится по HTTPS. Живые скрипты дублируются в orchestration/scripts для долговечности.

## Graph-pulse мост и vault-экспорт

- Крон-валидатор исполняет только скрипты внутри scripts-каталога крона; симлинк-запись резолвится к цели вне каталога и блокируется. Мост: реальная копия в scripts-каталоге + `cd "$(dirname "$0")" && exec /home/thomas/build/bin/python3 <script> "$@"` — интерпретатор пинить абсолютом: PATH у крона — окружение демона, не шелла, голый `python3` резолвится в системный питон без сторонних модулей → ModuleNotFoundError только в кроне, хотя тот же мост вручную зелёный. То же внутри скриптов, зовущих сабпроцессы: `PYTHON = Path("/home/thomas/build/bin/python3")`, не `sys.executable` по умолчанию.
- `cp источник <симлинк>` пишет СКВОЗЬ симлинк (внешняя цель остаётся старой копией) — сначала rm симлинка, потом cp.
- Копия скрипта между проектами несёт старые абсолютные пути внутри: при file-not-found grep-ать копию по старому корню проекта и править ВСЕ константы (SCRIPT/CONFIG/VERIFY_SCRIPT/VAULT), включая verify-скрипты, зовущиеся сабпроцессами.
- `from frontmatter import Frontmatter` — это PyPI-пакет `frontmatter`; `python-frontmatter` даёт модуль с тем же именем `frontmatter`, но другим API (`load()`) и они конфликтуют — сначала импорт в скрипте, потом установка.
- Vault-репо после переустановки ОС: задать repo-local identity (`git -C <vault> config user.name/user.email`) — иначе автокоммиты экспортёра падают с exit 128.
- Утраченный конфиг vault (`.obsidian/graph.json` и т.п.) восстанавливать из истории vault: `git log --all --oneline -- <path>` → `git show <sha>:<path>` — подлинник вместо пересочинения.
- Верифицировать мост «как его зовёт крон»: `cd /home/thomas/.hermes/scripts && bash <bridge>.sh` — ручной прогон из своего cwd с шелл-PATH ничего не доказывает, расхождение вскрывается только в среде крона.
- Модули, нужные крону, ставить в запиненный интерпретатор: `/home/thomas/build/bin/python3 -m pip install --break-system-packages <pkg>` — `uv pip install --system` для build-питона не прилипает. Сначала импорт в целевом скрипте, потом установка: у пакетов-тёзок (`frontmatter` vs `python-frontmatter`) одно имя модуля и разный API — они конфликтуют.
- Машина эволюционирует СВОИ скрипты между волнами: перед репатчем файла перечитать его и глянуть git diff/mtime — ночной цикл мог уже запинить интерпретатор или починить пути; копия из памяти агента затрёт правки машины своей старой версией.

## Авто-релиз конвейера — Lord → Producer (с 02 ноя 2026)

Вердикт Владыки `ВЕРДИКТ: <проект> — ГОРЯЧИЙ` + `l3_critic stabilen` = автоматический релиз без участия владельца. Продюсер:
1. Тегирует коммит `vX.Y.Z` и пушит тег в GitHub.
2. Копирует APK в `~/apkexport/` как `<project>-vX.Y.Z-<имя>.apk` (`find . -name '*.apk'` → `cp` без перезаписи).
3. Пишет отчёт `reports/release-<project>-vX.Y.Z-<дата>.md`.
4. Доставляет отчёт файлом через `hermes send --to telegram:<chat>:<topic> MEDIA:<путь>` в топик 252.

Чек-лист релиза: код холодный, нет `[СР]`, `check_roster` rc=0, UI-гейт пройден, артефакты художника/музыканта закоммичены. Если ВЕРДИКТ ≠ ГОРЯЧИЙ или l3_critic ≠ stabilen — релиз не запускается, отчёт «релиз не запущен: не выполнены условия».

## l3_critic gate перед коммитом кодера (с 02 ноя 2026)

Кодер запускает `python3 /home/thomas/LivingCode/orchestration/scripts/l3_critic.py <deliverable> <criteria>` ПЕРЕД каждым коммитом:
- `stabilen` — закоммитить изменения.
- `regress` — не коммитить, исправить код, повторить проверку.
- `nuzhna_rabota` — указать в отчёте, что требуется доработка.

## Graphify — граф знаний кодовой базы (установлен 02 ноя 2026)

Установка: `uv tool install graphifyy` (даёт команды `graphify` и `graphify-mcp`, v0.9.97).
- Построение графа: `graphify <путь_к_проекту>` → `graphify-out/` (graph.html, graph.json, GRAPH_REPORT.md).
- MCP-сервер для агентов: `graphify <путь> --mcp` (stdio).
- Установка скилла в Hermes: `graphify install --platform hermes`.
- Пример: граф `elemental-life-2` — 798 узлов, 1413 рёбер, 65 сообществ, 82% EXTRACTED / 18% INFERRED / 0% AMBIGUOUS, 0 токенов.
- См. `references/graphify-install.md` для развёрнутой процедуры.

## Обновление TELEGRAM_BOT_TOKEN в профиле (с 02 ноя 2026)

Токен живёт в `~/.hermes/profiles/cathedral/.env` — две строки (закомментированная и активная). Обновлять обе. После изменения шлюз нужно перезапустить — `hermes gateway restart` заблокирован изнутри процесса шлюза (SIGTERM гасит дочерние процессы), используйте отдельный процесс/оболочку вне текущего терминала.

## Структура роя v3 — Self-HPO + A-Evolve (с 02 ноя 2026)

Удалённые роли (избыточные/не работают): `LV-night-artist`, `LV-night-musician` (Script not found), `LV-ui-gate` (встроено в кодера/артиста), `LV-coder-project1..4`, `LV-coder-paranoidx` (пустые промпты).
Новая роль: `LV-harness-opt` (бывший `LV-supervisor`) — H-step Self-HPO: раз в сутки оптимизирует `jobs.json` + промпты на основе attempt-логов и l3_critic.
Каждый кодер = одна роль на проект, 1 пункт плана за запуск, l3_critic перед коммитом.

## Pitfalls — доставка отчётов и шлюз (с 02 ноя 2026)

- `elemental-life`/`cybertarot` rc=75 «Unknown remote outcome» — движок не может завершить вызов модели через шлюз; `hermes cron run` зависает на таймаут. Корневая причина — шлюз Telegram не отвечает (старый токен, недоступный бот, или топик не зарегистрирован у бота).
- `hermes send MEDIA:<path>` падает с `No deliverable text or media remained after processing MEDIA tags` — шлюз не доходит до бота Telegram, а перезапуск шлюза изнутри его же процесса заблокирован (SIGTERM гасит дочерние). Обход: inline curl на Bot API целевого бота (`sendDocument`, `sendPhoto`), токен из .env профиля во время выполнения. Проверять `hermes send --list telegram` и токен в `.env` профиля.
- Питание GodModeCoder (профиль thomas) вместо Cathedral: профиль задаёт идентичность отправителя, подтверждать через `GET /getMe`.
- Топик Telegram должен существовать у бота и быть виден в `hermes send --list telegram` — несуществующий topic_id ведёт к таймауту, а не к ошибке «not found».

## Related Skills

- `hermes-agent` – Core agent configuration
- `hermes-cronjob` – Managing scheduled tasks
- `hermes-tts` – Text-to-speech configuration