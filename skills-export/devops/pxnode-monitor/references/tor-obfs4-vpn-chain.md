# Tor за VPN-цепью на PXNode: DPI режет tor-TLS и лечение obfs4-мостами

Проверено 25.08.2026. Симптом: tor (paranoidx-tor-server.service) висит на bootstrap 10–14%,
лог завален `Failed to find node for hop #1` / `unexpected eof while reading REASON=TLS_ERROR`,
при этом сама VPN-цепь (xray socks 10815 → NL exit) полностью рабочая.

## Диагностика (порядок важен)

1. Убедиться, что цепь жива: `curl --socks5-hostname 127.0.0.1:10815 https://api.ipify.org`
2. Plain TLS через цепь к обычным сайтам (github, torproject.org) — если ОК, транспорт не виноват.
3. TCP через цепь к релеям tor на 9001/9100 — открывается, но tor-TLS рвётся ⇒ **DPI фингерпринтит
   сам tor v3-handshake**, а не порт. `ReachableAddresses *:443` НЕ помогает (DPI смотрит хендшейк,
   не порт). Не тратить время на этот вариант.
4. Реальное состояние tor смотреть через Control Port (9051), а не только лог:
   `GETINFO status/bootstrap-phase`, `GETINFO circuit-established`, `GETINFO circuit-status`,
   `GETINFO entry-guards` (все гварды down + протухший cached-microdesc-consensus = мёртвый tor).
5. SIGNAL NEWNYM / SIGNAL RELOAD не лечат DPI-блокировку — сразу переходить к мостам.

## Лечение: obfs4 bridges

```bash
sudo apt-get install -y obfs4proxy
# свежие мосты (встроенный список BridgeDB):
curl -s "https://bridges.torproject.org/moat/circumvention/builtin" -X POST \
  -H "Content-Type: application/vnd.api+json"
```

В torrc-server добавить:
```
UseBridges 1
ClientTransportPlugin obfs4 exec /usr/bin/obfs4proxy
Bridge obfs4 <ip:port> <fp> cert=... iat-mode=...
```
Затем `systemctl --user restart paranoidx-tor-server.service`. Bootstrap доходит до 100% за ~5 c.

## Control Port SAFECOOKIE — рабочий порядок байт

Стандартная спека говорит HMAC(cookie+server_nonce+client_nonce), но на этом инстансе работает
**cookie + client_nonce + server_nonce** (проверено, auth проходит только в этом порядке):

```python
cn = os.urandom(32)
r = cmd(f'AUTHCHALLENGE SAFECOOKIE {cn.hex()}')
sn = bytes.fromhex(re.search(r'SERVERNONCE=(\w+)', r).group(1))
msg = cookie + cn + sn
chash = hmac.new(b'Tor safe cookie authentication controller-to-server hash',
                 msg, hashlib.sha256).hexdigest().upper()
cmd(f'AUTHENTICATE {chash}')
```

Готовый диагностический скрипт: `/home/thomas/bin/tor-diag.py` (флаги --newnym/--reload).

## Питфоллы

- Мосты с BridgeDB отмирают; при рецидиве «STUCK» — взять свежую пачку той же командой.
- Монитор должен показывать честный STUCK: последний `Bootstrapped N%` искать по ВСЕМУ логу
  (не по хвосту 12KB — там могут быть часы ошибок без bootstrap-строк), плюс счётчик
  `Failed to find node` в хвосте ≥5 ⇒ «Tor не строит цепи».
