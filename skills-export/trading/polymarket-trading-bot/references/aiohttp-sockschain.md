# aiohttp через SOCKS-цепь Параноида (и любой Tor/socks5h-выход)

## Симптом
`curl` с `socks5h://127.0.0.1:10815` к внешнему HTTPS (напр. `api.elections.kalshi.com`)
отдаёт валидный JSON. Тот же хост через `aiohttp.ClientSession()` с теми же
`HTTP_PROXY/HTTPS_PROXY` env падает:

```
aiohttp_socks / ssl: CERTIFICATE_VERIFY_FAILED certificate verify failed:
Hostname mismatch, certificate is not valid for 'api.elections.kalshi.com'
```

Причина: aiohttp по умолчанию **резолвит DNS локально**. Локальный резолвер
попадает под перехват провайдера → TLS-сертификат выдан регулятором
(`.juegoilegal.es` и т.п.) → hostname mismatch. `curl` с `socks5h://` резолвит
DNS *через прокси*, поэтому видит настоящий хост и валидный сертификат.

## Решение (проверено 2026-08-25, работает)
1. Поставить `aiohttp-socks` (пакет даёт `ProxyConnector`):
   `uv add aiohttp-socks`  (тянет `python-socks`).
2. В клиенте строить сессию с явным SOCKS-коннектором и `rdns=True`
   (remote DNS — резолв через прокси, как `socks5h`):

```python
import os, aiohttp
from aiohttp_socks import ProxyConnector

proxy = os.getenv("POLYMARKET_PROXY") or os.getenv("HTTP_PROXY") or os.getenv("HTTPS_PROXY")
if proxy and proxy.startswith("socks5"):
    proxy_url = proxy.replace("socks5h", "socks5")   # aiohttp_socks не ест 'h'
    connector = ProxyConnector.from_url(proxy_url, rdns=True)
else:
    connector = aiohttp.TCPConnector()
session = aiohttp.ClientSession(connector=connector)
```

`rdns=True` — ключевое. Без него `socks5://` резолвит локально и ловит тот же
SSL-мисматч. `socks5h` → `socks5` замена обязательна: `aiohttp_socks` бросает
`ValueError: Invalid scheme component: socks5h`.

## Нюансы
- Нативный SDK Polymarket (httpx) сам читает `HTTP_PROXY` и ходит нормально —
  проблема только у прямого aiohttp. Если можно, используй httpx/SDK.
- Закрывай сессию (`await session.close()`) — иначе `Unclosed client session`
  warning. Singleton-клиент с `get_client()` + `await close()` на выходе.
- Kalshi `/markets` требует параметр `tickers` (не `event_ticker`); цены в
  **центах** (0–100), делить на 100 для [0,1] вероятности. `/events?status=open`
  отдаёт тикеры, по ним батчами по 20 дёргаем `/markets?tickers=...`.
