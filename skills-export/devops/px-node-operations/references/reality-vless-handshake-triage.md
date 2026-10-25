# REALITY / VLESS handshake — диагностика и починка

Триаж для связок вида `SOCKS inbound → VLESS+REALITY outbound → локальный VLESS+REALITY server`.
Проверено на хосте thomas, 24.10.2026, бинари Xray 26.10.21 (новый) и 26.3.27 (старый).

## Симптом → диагноз

| Симптом | Диагноз | Где смотреть |
|---|---|---|
| `curl: (35) TLS connect error: ... unexpected eof while reading` | Сервер отверг handshake | лог сервера: `REALITY: processed invalid connection ... handshake did not complete successfully` |
| `Failed to start: ... non-empty "shortIds", please use "shortId" instead` | В клиентском `realitySettings` есть и `shortId`, и массив `shortIds` | конфиг клиента |
| Первый коннект ~5 с, второй 0.1–0.6 с | Ожидание стартового зонда dest (не баг) | см. «5-секундная задержка» ниже |
| `Connection refused` / клиент не подключается | Серверный процесс не поднят | `ss -ltnp`, `systemctl --user list-units` |
| После rotate через API: SOCKS :10810 мёртв, сервер жив со старыми ключами | Rotate-путь API ломает пару: HUP убивает клиента, `systemctl --user` в system-сервисе — no-op | `references/vless-rotate-and-watchdogs.md` |

## Причина 1 — лимит 8192 байт в REALITY (баг Xray #6356)

**Механизм.** Сервер REALITY крадёт TLS-handshake у dest. Парсер в `XTLS/REALITY/tls.go`
имеет жёсткий лимит буфера:

```go
var ( size = 8192; ... )
...
handshakeLen = recordHeaderLen + Value(s2cSaved[3:5]...)
if handshakeLen > size { break f }   // too long → соединение закрывается
```

`www.microsoft.com` отдаёт Certificate-record **8273 Б** → 8273 > 8192 → `break f`.
Аутентификация при этом проходит (`hs.c.conn == conn: true`), поэтому в логах это выглядит
как «общая неудача handshake», а не «неверный ключ/shortId».

**Версии.** Баг закрыт в Xray 26.10.21 (upstream: XTLS/REALITY#33 — буфер 17 KiB).
В 26.3.27 — баг жив.

**Диагностика без домыслов.** Включи `show: true` в `realitySettings` сервера, `loglevel: debug`.
Строка `REALITY ... Certificate: NNNN` даёт размер record'а цели.
Если NNNN > 8192 → это оно.

**Замер реальных цепочек** (openssl, сумма DER всех сертификатов + TLS-оверхед):

```bash
for d in www.microsoft.com www.cloudflare.com www.google.com www.apple.com one.one.one.one; do
  timeout 15 openssl s_client -connect "$d:443" -servername "$d" -showcerts </dev/null 2>/dev/null \
    | awk '/BEGIN CERT/,/END CERT/' > /tmp/ch.pem
  # сумма размеров каждого cert в цепочке (осторожно с base64-склейкой — декодировать по одному)
  ...
done
```

Ориентиры: microsoft ~8273 ❌ · cloudflare ~2520 ✅ · google ~2475 ✅ · apple ~3246 ✅ · one.one.one.one ~2322 ✅

**Фиксы (любой из двух):**
1. Обновить серверный бинарь до 26.10.21+ — баг починен.
2. Сменить dest на сайт с цепочкой < 8192 Б **и синхронно** поменять `serverName` на клиенте.
   Тогда работает даже на 26.3.27.

**Контрольный эксперимент (обязателен).** Меняешь ТОЛЬКО dest, оставляя uuid/ключ/shortId/flow/бинари.
Если заработало — причина в dest, а не в ключах.

## Причина 2 — `shortIds` в клиентском конфиге

Клиенту массив `shortIds` не нужен (это серверная опция). Оба `shortId` и `shortIds` в клиенте →
конфиг не грузится на ЛЮБОМ бинаре:

```
infra/conf: Failed to build REALITY config. > non-empty "shortIds", please use "shortId" instead
```

Фикс: убрать `shortIds` из клиентского `realitySettings`, оставить только `shortId`.
Проверка: `xray run -test -c <config>` → `Configuration OK`.

## 5-секундная задержка первого коннекта — это НЕ баг

В `XTLS/REALITY/tls.go` сервер после старта зондирует dest, чтобы посчитать длины
post-handshake-записей. Пока зонд не готов, входящее соединение крутится в цикле:

```go
for {
    if val, ok := GlobalPostHandshakeRecordsLens.Load(key); ok { ...; break }
    time.Sleep(5 * time.Second)
}
```

Отсюда ровно 5.001 с на ПЕРВОМ коннекте; на втором — 0.1–0.6 с.

**Как отличить от сетевой проблемы:**

| Тест | Ожидаемый результат |
|---|---|
| Коннект через 15 с после старта сервера | http=200 за ~0.2 с ⇒ это зонд |
| dest = IP-литерал (DNS исключён) | задержка остаётся ⇒ DNS ни при чём |
| Второй коннект подряд | быстрый ⇒ не сеть |

**Практика:** в тестах использовать `--connect-timeout 30`, не 3. Ранние «таймауты» с
`--connect-timeout 3` — артефакт теста, а не отказ.

## Прод-топология: клиент есть, сервера нет

На хосте схема была:
```
SOCKS5 :10810 (прод-клиент) → VLESS+REALITY → 127.0.0.1:10813 (VLESS-сервер) → интернет
```
Прод-клиент жил (pid, `~/bin/v2ray/xray run -c ~/bin/v2ray/config.json`), а на 10813
никто не слушал → `TLS connect error: unexpected eof while reading`.

Причины разрыва в deploy-скрипте `scripts/setup-vless.sh`:
- зашит путь `/home/tomas` (у пользователя `/home/thomas`) → `XRAY_BIN` и `MAIN_CONFIG` неверны;
- `DATA_DIR=~/.local/share/simplex-node` не создаётся, юнит `vless-server.service` не регистрируется;
- docker-compose: `v2ray: заменён на нативный xray бинарник` — сервис выпилен, нативный сервер не поднят.

**Проверка ключа без печати секретов** (сверка прод-клиента с серверным конфигом):

```python
import json, hashlib, subprocess, re
h = lambda s: hashlib.sha256(s.encode()).hexdigest()[:12]
prod = json.load(open('/home/pxnode/bin/v2ray/config.json'))
scratch = json.load(open('<server-config>.json'))
pk  = prod["outbounds"][0]["streamSettings"]["realitySettings"]["publicKey"]
sk  = scratch["inbounds"][0]["streamSettings"]["realitySettings"]["privateKey"]
out = subprocess.run(['<xray>','x25519','-i',sk],capture_output=True,text=True).stdout
derived = re.search(r'Password \(PublicKey\): (\S+)',out).group(1)
print(h(pk), h(derived), pk==derived)   # только хэши, не сами ключи
```

Если пара совпала — сервер был задуман с этими же ключами, просто не поднят.

## Чек-лист для связки

1. `xray run -test -c` на клиенте и сервере → `Configuration OK`.
2. Сверить ключи (публичный из приватного) + uuid + shortId + serverName ↔ serverNames.
3. `show: true` на сервере → в логе нет `processed invalid connection`.
4. Матрица: сервер-бинарь × клиент-бинарь × dest. Один прогон, все 4 комбинации.
5. Проверка с `--connect-timeout 30`, минимум 3 попытки (холодный + тёплые коннекты).
6. Отдельно замерить достижимость dest: `curl -w '%{time_namelookup} %{time_connect} %{time_appconnect}'`.
   microsoft от этой машины был нестабилен (то 0.17 с, то 15+ с без байта) — ещё один повод уйти с него.

## Артефакты

Отчёт и готовые конфиги: `/home/thomas/.hermes/cache/scratch/`
(`FINAL-server-10816-*.json`, `FINAL-client-10820-*.json`, `PROD-server-10813.json`,
`PROD-client-10820.json`, `PROD-vless-server.service`, `reality-diagnosis-*.md/.png`).

Бинари:
- `/home/thomas/.local/share/xray-official/xray` — 26.10.21, баг 8192 починен (новый).
- `/home/pxnode/bin/v2ray/xray` — заменён на 26.10.21 (откат — `xray.26.3.27.bak` рядом).
- Прод-сервер на :10813 — systemd `--user`-юнит с supervisor-обёрткой; поведение
  после rotate и надзор — `references/vless-rotate-and-watchdogs.md`.
