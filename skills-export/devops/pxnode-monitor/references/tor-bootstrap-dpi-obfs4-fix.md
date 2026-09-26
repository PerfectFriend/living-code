# Tor + DPI: почему Tor не доходит до 100% на ноде через NL-VPN-цепочку

## Симптом у ноды (paranoidx-tor-server.service)
- bootstrap доходит до 10-14%, встаёт. В логе:
  `Failed to find node for hop #1... Discarding this circuit.` (дюжинами ~79/час)
- `GETINFO status/circuit-established` = 0
- Системное API-chip `vpnchain.socks_ok` = true, exit_IP ONLINE (144.31.237.76 NL),
  обычный HTTPS через цепь летает (`github.com`, `torproject.org` за 0.4с).
- Коннект-тест узла показывает: TCP `create_connection` к relay:443 OK.

## Диагноз
DPI (в нашей цепочке скорее на выходе VPN2/server-side NL) по фингерпринту TLS handshake
распознаёт ТОР (хотя порт 443) и рвёт соединение. `unexpected EOF while reading` в логах —
симптом man-on-midd-party tampering. REACHABLEAddresses *:443 не помогает потому что DPI
смотрит содержимое, а не порт.

## Лечение
1. apt install obfs4proxy
2. torrc-server добавить:
   ```
   UseBridges 1
   ClientTransportPlugin obfs4 exec /usr/bin/obfs4proxy
   Bridge obfs4 <ip:port> <fp> cert=... iat-mode=<0|1>  (6 штук свежих)
   Socks5Proxy 127.0.0.1:10815   # как было, сохранить
   ```
   (без ReachableAddresses — оно не помогает против DPI по TLS)
3. systemctl --user restart paranoidx-tor-server.service
4. Verify: в логе tor-server.log серии `Bootstrapped 100% (done)` подряд;
   `tor-diag.py /home/thomas/bin/tor-diag.py` → circuits=14 BUILT;
   `curl check.torproject.org/api/ip --socks5 9050` → IsTor true

## BridgeDB builtin API (бралось 25.08.26)
`curl -s 'https://bridges.torproject.org/moat/circumvention/builtin' -X POST -H 'Content-Type: application/vnd.api+json'`
→ `{"obfs4":["obfs4 37.218.245.14:... cert=..."]}` (6-9 строк). Привязки рослого живём недели.

## Tor control-port auth (важно: нестандартный порядок HMAC)
`AUTHCHALLENGE SAFECOOKIE <client_nonce_hex>` → получаем SERVERHASH + SERVERNONCE.
HMAC ключ = `b'Tor safe cookie authentication server-to-controller hash'`,
msg = **cookie + client_nonce + server_nonce** (обратите внимание! НЕ cookie+srv+cli как в doc,
на этом инстансе был именно cookie+cli+srv — проверено fire-testing 2026-08-25).
Оба варианта на всякий случай пробовать перед отказом.

Diag-скрипт: /home/thomas/bin/tor-diag.py (добавить флаг --newnym для clear circuits).

## Как авто-лечить (node-monitor)
Функция _tor_check_and_heal (была добавлена в node-monitor.py на 2026-08-25):
- чекает bootstrap% из лога и circuits из control-port
- 1-й провал → просто restart paranoidx-tor-server.service
- >=2-й провал (и раз в 10 мин) → fetch свежих мостов с BridgeDB + rewrite torrc + restart
- TG alert при state-transition
- cooldown 30 мин на повторные алармы
