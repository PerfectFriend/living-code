# Tor через VPN-цепь: DPI-блокировка и лечение через obfs4 мосты (2026-08-25)

## Симптом
Tor (paranoidx-tor-server.service, torrc с `Socks5Proxy 127.0.0.1:10815`) вис на bootstrap
10–14%: `unexpected eof while reading REASON=TLS_ERROR` к релеям. Цепь xray при этом живая
(curl через socks://10815 → github за 0.4s).

## Диагностика (проверено)
- Plain TLS к релею :443 через цепь → OK (TLSv1.3).
- Tor-TLS к релеям :9001/:9100 И :443 → обрыв handshake.
- Вывод: DPI на выходном VPN-сервере фингерпринтит **сам tor v3-handshake** (self-signed cert,
  размер ClientHello), а не порт. `ReachableAddresses *:443` НЕ помогает.

## Рабочее лечение
1. `sudo apt-get install -y obfs4proxy`
2. Свежие мосты: POST `https://bridges.torproject.org/moat/circumvention/builtin`,
   header `Content-Type: application/vnd.api+json`, body `{"bridges":null,"country":null}`
   → JSON `.obfs4[]`, строки вида `obfs4 IP:PORT FP cert=... iat-mode=N`.
3. В torrc:
   ```
   UseBridges 1
   ClientTransportPlugin obfs4 exec /usr/bin/obfs4proxy
   Bridge obfs4 ...
   ```
4. `systemctl --user restart paranoidx-tor-server.service` → 100% за ~5 сек, 14 BUILT circuits.

## Control port SAFECOOKIE auth (рабочий порядок!)
HMAC message = `cookie + client_nonce + server_nonce` (**клиент ПЕРЕД сервером**),
не как в некоторых доках (`cookie+server+client` даёт mismatch 515).
Ключи: `Tor safe cookie authentication {server-to-controller|controller-to-server} hash`.
Проверка здоровья: `GETINFO status/circuit-established` (=1) + последний `Bootstrapped N%`
из лога (искать по ВСЕМУ логу, не по хвосту — хвост может быть забит спамом
`Failed to find node for hop #1` при битых гвардах).

## Auto-heal в node-monitor.py (встроено 25.08)
`_tor_check_and_heal()`: здоров = bootstrap≥100% AND circuit-established=1.
Лестница: 1-й провал → restart сервиса; 2-й+ → свежие мосты из BridgeDB + перезапись
`Bridge ...` строк в torrc + restart. Кулдауны: действие ≤1/10мин, TG-алерт ≤1/30мин.

## Грабли монитора этого же вечера
- `_refresh_ui`: рендеры вкладок ОБЯЗАНЫ быть изолированы try/except по одному —
  одно исключение в цепочке оставляет все последующие вкладки пустыми.
- Массовые точечные patch'и одного большого файла (node-monitor.py) разваливают функции
  (вставка в середину другой функции). Править одним скриптом: прочитать файл, один
  осмысленный splice, ast.parse до записи.
- chain.json аутбаунды называются `hop1` и `proxy` (не vpn1/vpn2).
