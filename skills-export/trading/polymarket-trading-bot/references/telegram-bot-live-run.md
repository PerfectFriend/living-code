# Telegram-бот GodModePolyBot: запуск вживую (проверено 2026-08-25, обновлено вечером)

## Конфигурация (.env, git-ignored)

```
TELEGRAM_BOT_TOKEN=<token from @BotFather>
GODMODE_API_KEY=<локальный dev-ключ, НЕ биржевой секрет>
GODMODE_API_BASE=http://127.0.0.1:3888   # именно BASE — bot.py читает это имя
GODMODE_PIN=<6-значный PIN для лендинга /api/v1/auth/login>
TELEGRAM_CHAT_ID=<id владельца для алертов>
```

- Переменная называется **`GODMODE_API_BASE`**, не `_URL`.
- Порт **3888**, НЕ 6666: 6666 входит в blocked-лист браузеров как unsafe
  порт (наследие IRC) — дашборд в Chrome просто не откроется. 6666 выпилен
  из всего проекта (src, web/dist бандл, docs). Перед выбором порта
  просканировать занятые (`ss -tlnp` + bash `/dev/tcp` проба).

## Запуск

Порядок важен: сначала API, потом бот. После ЛЮБОЙ правки .env оба
перезапустить — env читается при старте процесса.

```bash
cd /home/thomas/projects/godmode-polybot
set -a && source .env && set +a
.venv/bin/python -m uvicorn src.api.server:app --host 127.0.0.1 --port 3888 &
.venv/bin/python -m src.cli.main telegram   # дефолт :3888
```

**Не использовать `uv run`** для фоновых сервисов: он изолирует env и не
прокидывает ни inline `VAR=val`, ни export — паттерн
`set -a; source .env; set +a` + прямой `.venv/bin/python`.

## Верификация до старта бота

```bash
curl -s http://127.0.0.1:3888/health
KEY=$(grep GODMODE_API_KEY .env | cut -d= -f2)
curl -s -H "X-API-Key: $KEY" http://127.0.0.1:3888/api/v1/status | head -c 300
```

Аутентификация API — заголовок **`X-API-Key`** (не Authorization/Bearer).
Логин лендинга — POST `/api/v1/auth/login` {api_key, pin}, constant-time
сравнение обоих + 0.4s задержка при промахе (анти-брутфорс); роут БЕЗ
require_api_key (иначе chicken-and-egg).

## Корневые грабли протекания прокси (все три — один корень!)

`src/clients/clob.py` на импорте делает `os.environ.setdefault("HTTP_PROXY",
socks5h://127.0.0.1:10815)` — ГЛОБАЛЬНО для всего процесса. Последствия и
фиксы:
1. httpx-клиент бота к локальному API шлёт запрос через Tor-цепь →
   «Server disconnected». Фикс: `httpx.AsyncClient(trust_env=False)`.
2. python-telegram-bot наследует прокси → api.telegram.org через цепь →
   цепь мигнула = polling умирает с необработанным TimedOut, бот молчит.
   Фикс: `NO_PROXY=api.telegram.org,127.0.0.1,localhost` перед стартом +
   crash-loop guard (`while True: run_polling(); except: sleep(10)`) — бот
   сам поднимается после сетевых сбоев.
3. Ретраи не помогают, если запрос в принципе идёт через цепь к localhost —
   чинить маршрут, а не повторять.

## Дашборд/лендинг

- Дашборд смонтирован И на `/`, И на `/app`: собранный index.html ссылается
  на ассеты абсолютными путями `/assets/...`, поэтому маунт только под /app
  ломает загрузку JS («Not Found»).
- Сплэш-гейт: position:fixed + z-index поверх всех SPA-маршрутов; снятие
  только после POST /auth/login; hashchange/popstate/опрос каждые 2с
  возвращают замок при потере сессии.
- Локали RU/EN: свой фон на локаль (splash-bg.jpg / splash-bg-alt.jpg),
  переключатель-пилюли, выбор в sessionStorage.

## Стратегии: включение end-to-end

Тумблер дашборда пишет `config.local.yaml` → `load_config()` обязан его
мержить (порядок: defaults < config.yaml < config.local.yaml), а
`TradingEngine._initialize_strategies()` — читать `config.strategies.enabled`
и синхронизировать registry.enable(). Разрыв любого звена = тумблер работает,
стратегия не запускается.

## Команды бота (11 + кнопочное меню)

/start /help /risk /positions /markets /order /strategies (+кнопки вкл/выкл)
/stats /status /app. Полное inline-меню: callback_data `m:*` (in-place edit,
«⬅️ Меню» внизу каждого экрана), стратегии — тумблеры `strat:*`.
`/status`: оркестратор, живость SOCKS-цепи 🟢/🔴, dry-run инвариант, капитал.

При старте бот честно пишет `Strategy X is a skeleton — skipped` для
неимплементированных стратегий — это by design, не ошибка.

## Безопасность

- Токен/PIN хранить только в `.env`; проверить `git check-ignore .env`.
- Засвеченный в чате токен ротировать через @BotFather `/revoke`.
