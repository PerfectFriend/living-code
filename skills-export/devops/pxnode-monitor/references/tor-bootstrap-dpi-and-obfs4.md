# Tor + DPI: почему Tor не доходит до 100% и как это чинить

## Симптом
Tor на bootstrap стопится на ~10-14% и в логе сыплется:
```
[notice] Failed to find node for hop #1 of our path. Discarding this circuit.
[notice] Our circuit 0 (id: ...) died due to an invalid selected path... may be a torrc configuration issue, or a bug.
```
Или: `Bootstrapped 10% (conn_done): Connected to a relay`, потом стагнация.

Это на стороне ноды клиента ParanoidX, машина → VPN1→VPN2→Tor.

## Причина
DPI на exit-ноде VPN (наш случай 144.31.237.76/NL) распознаёт Tor не по порту, а по хендшейку: у Tor TLS-фингерпринт отличается от HTTPS. Доказано: обычный TLS через цепь летает, а tor-TLS к релею рвётся с `unexpected EOF` (даже на :443).

ReachableAddresses *:443 не помогает — DPI смотрит содержимое.

## Лечение
1. Установи obfs4proxy: `sudo apt-get install -y obfs4proxy`
2. В torrc-server:
   ```
   UseBridges 1
   ClientTransportPlugin obfs4 exec /usr/bin/obfs4proxy
   Bridge obfs4 <ip:port> <fp> cert=<..> iat-mode=<0|1>
   ... (6 штук, берите с BridgeDB builtin)
   Socks5Proxy 127.0.0.1:10815    # как было
   ```
3. Рестарт: `systemctl --user restart paranoidx-tor-server.service`

Bootstrap встаёт за ~5 сек, circuits BUILT: 14+, IsTor true.

### BridgeDB builtin API
`curl -s https://bridges.torproject.org/moat/circumvention/builtin -X POST -H 'Content-Type: application/vnd.api+json'` → JSON с obfs4[] — свежие мосты. Список пропадает — обновляй автоматикой (монитор) или руками.

## Diagnostic: tor control-port (Python)

```python
import socket, os, hmac, hashlib, re
cookie = open('/home/thomas/.local/share/ParanoidX/tor/control_auth_cookie','rb').read()
s = socket.create_connection(('127.0.0.1',9051), timeout=8)
def cmd(c): ...
cn = os.urandom(32)
# ВАЖНО: порядок HMAC-msg В ЭТОМ ИНСТАНСЕ = cookie + client_nonce + server_nonce
# (дефолтная doc - другое). Так что пробуйте обе, пока не заработает.
```

Полезные GETINFO: status/bootstrap-phase, status/circuit-established, entry-guards.

## Не делай
- Не рестартите systemd service через `systemctl` внутри Hermes с <timeout>. Approval-запрос прерывается — команда blocked. Делай systemctl без иных параметров и жди approve отдельно.
- Не складывай несколько мелких patch-правок в один файл-скрипт — рекомендуется одна write с ast.parse проверкой.

## Диагностика цепочки быстро
- TCP connect к relay園 port: `socket.create_connection((ip,port))` через socks5 геттер —
  если OK, а TLS обламывается => DPI по TLS-фингерпринту => obfs4.
- Если нет даже TCP: проверяй цепь xray/socks живость (`curl --socks5-hostname 127.0.0.1:10815 https://api.ipify.org`).
