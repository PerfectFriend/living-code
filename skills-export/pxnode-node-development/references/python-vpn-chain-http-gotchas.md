# Python-клиенты через VPN-цепь Параноида: проверенные грабли (25.08.26, godmode-polybot)

Все паттерны проверены в живом проекте (/home/thomas/projects/godmode-polybot) на реальной цепи
socks5h://127.0.0.1:10815 (VPN1→VPN2→Tor). Не теория.

## 1. aiohttp + SOCKS-цепь: SSL hostname mismatch

Симптом: `curl --proxy socks5h://...` работает, а aiohttp падает
`SSL CERTIFICATE_VERIFY_FAILED: Hostname mismatch`.
Причина: aiohttp резолвит DNS ЛОКАЛЬНО (перехваченный провайдером резолвер отдаёт мусорный IP).
Фикс:

```python
from aiohttp_socks import ProxyConnector  # pip: aiohttp-socks (тянет python-socks)

proxy = os.getenv("HTTP_PROXY")  # socks5h://127.0.0.1:10815
proxy_url = proxy.replace("socks5h", "socks5")   # python_socks НЕ знает схему socks5h
connector = ProxyConnector.from_url(proxy_url, rdns=True)  # rdns=True = DNS через прокси
session = aiohttp.ClientSession(connector=connector)
```

Два гвоздя: (a) `parse_proxy_url` кидает `Invalid scheme component: socks5h` — нормализовать в
socks5; (b) удалённый DNS включается флагом `rdns=True`, а не суффиксом `h`.

## 2. uv run изолирует env — ключи не доходят до процесса

- `uv run cmd` НЕ грузит `.env` и НЕ наследует inline-префиксы надёжно (`VAR=x uv run ...` теряется
  между вызовами). Симптом: API отвечает 503 "not configured" хотя `.env` заполнен.
- Надёжный запуск серверов проекта:
  ```bash
  set -a && source .env && set +a && .venv/bin/python -m uvicorn src.api.server:app --port 6666
  ```
- SDK polymarket (httpx) читает `POLYMARKET_PROXY` → `os.environ.setdefault("HTTP_PROXY", ...)`
  делается ВНУТРИ клиента при инициализации — тесты без `load_dotenv()` молча ходят напрямую и
  получают перехват вместо данных (симптом: 0 маркетов вместо 500).

## 3. uvicorn + httpx keep-alive гонка ("Server disconnected without sending a response")

uvicorn закрывает простаивающие соединения (~5s), httpx переиспользует их из пула → разрыв.
Фикс в тонком API-клиенте (Telegram-бот): таймаут 30s + ОДИН ретрай только на
`httpx.RemoteProtocolError` (другие ошибки не ретраить). Один ретрай полностью закрывает гонку.

## 4. Кросс-биржевой матчинг рынков (Kalshi↔Polymarket): ложные пары

- `difflib.SequenceMatcher` на длинных вопросах даёт мусор: "Musk visit Mars" ↔ "Trump visit
  South Korea" = 0.60 similarity → фейковый арбитраж 9000bps. Порог должен быть ≥0.85 И плюс
  пересечение значимых слов (стоп-слова will/the/win/visit вычесть).
- Gamma `outcome_prices` в payload приходит None — цены брать из живых стаканов (best ask),
  книги дёргать ТОЛЬКО для текстовых совпадений (единицы, не сотни).
- Kalshi REST: `/markets` требует `tickers=` (event_ticker не работает); цены в ЦЕНТАХ (9=$0.09);
  `/events?with_nested_markets=true` отдаёт markets внутри event. Клиент read-only, без аккаунта.
- Kalshi через цепь живой (перехват провайдера его не режет, в отличие от Polymarket напрямую).

## 5. Telegram-бот (python-telegram-bot): кнопочное меню

- Полное меню: /start шлёт InlineKeyboardMarkup с callback_data `m:<section>`, каждый экран
  заканчивается кнопкой «⬅️ Меню» (`m:home`). Роутер: один `CallbackQueryHandler(pattern="^m:")`,
  экраны делают `q.edit_message_text(...)` (in-place, не спамят сообщениями).
- Кнопка mini-app требует `WebAppInfo(url=...)`, голый dict {"url":...} не проходит типизацию.
- `parse_mode="Markdown"` (не MarkdownV2!) для пользовательских текстов с дефисами/цифрами —
  MarkdownV2 требует экранировать `-!.#` и валится `BadRequest: Can't parse entities` на
  неэкранированном дефисе.
