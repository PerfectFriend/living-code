# Onion reachability testing (PXNode hidden services)

## Standalone tester
`/home/thomas/bin/onion-reach-test.py` — reads `hostname` files from
`~/.local/share/ParanoidX/tor/hidden_services/*/`, parses virtual ports from
`torrc-server`, and SOCKS5-CONNECTs to each `.onion` via `127.0.0.1:9050`.
This tests the REAL external reachability (descriptor published in HSDirs,
intro points answering, rendezvous circuit builds) — not just local backend up.

## SOCKS5-over-Tor result codes (seen live 2026-08-25)
- rep 0x00 → onion circuit OK (service reachable from outside)
- rep 0x01 ("general failure", arrives in ~1s) → Tor cannot find the onion
  descriptor in its own descriptor cache → HS did not publish (e.g. after
  restart with bad chain) or intro circuits never built
- tor-specific: 0xF6 = onion descriptor not found, 0xF7 = intro circuit failed
- timeout ~25-45s → rendezvous slow or backend dead
- rep 0x05 "connection refused" → rendezvous OK but local backend port dead

## Gotchas found this session
1. **XFTP port mapping**: docker maps `127.0.0.1:5225->443/tcp`, so torrc must
   read `HiddenServicePort 443 127.0.0.1:5225` — NOT `127.0.0.1:443` (nothing
   listens on host :443). Fixed 2026-08-25.
2. **Tor caches HS config** — GETCONF HiddenServicePort on control :9051 showed
   the OLD mapping after file edit until `systemctl --user restart
   paranoidx-tor-server`. Always re-check with GETCONF, not just the file.
3. **After tor restart onion tests can ALL fail for ~5 min**: HS intro circuits
   and HSDir descriptor publishing take time after Bootstrap 100%. Do not panic
   on first post-restart run; re-run after ~2-5 min.
4. Control-port AUTHENTICATE: `AUTHENTICATE <hex-cookie>` (NO quotes) works;
   `AUTHENTICATE "<hex>"` returned "Wrong length on authentication cookie".
5. `GETINFO hs/service/desc/id/<onion-id>` on control port tells you whether the
   local tor has the service's descriptor — distinguishes "service never
   published" from "network path broken".

## DNS-through-Tor — РЕАЛИЗОВАНО и проверено 2026-08-25 вечер
Добавлено в torrc-server (backup: `torrc-server.bak-dns`):
`DNSPort 127.0.0.1:5353`, `AutomapHostsOnResolve 1`,
`AutomapHostsSuffixes .onion,.exit`. После рестарта тора в логе
«Opened DNS listener connection (ready) on 127.0.0.1:5353».
Smoke пройден: `dig @127.0.0.1 -p 5353 <onion>` → automapped адрес,
`dig @127.0.0.1 -p 5353 example.com` → реальный clearnet IP через exit.
Guard-скрипт (различение «onion мёртв» vs «exit мёртв») ещё не написан.

## ДВА ТОРОВ = race condition дескрипторов (главный урок 2026-08-25)
Обнаружены одновременно работающие:
- docker-контейнер `ParanoidX-tor` (SOCKS :9050 + DNS :5353, HS на docker-сеть)
- systemd `paranoidx-tor-server.service` (ControlPort :9051, те же ключи HS)

Одинаковые onion-ключи в двух торах → оба публикуют разные дескрипторы в HSDirs →
клиенты получают случайный intro → флюктуации «то OK, то 0x01/0x05». Диагностика:
`ss -tlnp | grep :9050` без процесса = слушатель в другом netns (docker!); искать через
`docker ps | grep tor` и `/proc/net/tcp` inode-поиск.

Решение владельца: полный отказ от докера. Нативная миграция SimpleX-стека:
1. Бинарники из контейнеров: `docker cp <ctr>:/usr/local/bin/<bin> ~/ParanoidX/bin/`
   (smp-server v7.0.1, xftp-server v7.0.1)
2. Данные+конфиги: `docker cp <ctr>:/etc/opt/simplex ~/ParanoidX/native/smp/etc` и
   `/var/opt/simplex → var`; XFTP использует пути `/etc/opt/simplex-xftp` (+var) — НЕ simplex!
3. Симлинки: `sudo ln -sfn ~/ParanoidX/native/{smp,xftp}/{etc,var} /{etc,var}/opt/simplex[-xftp]`
4. Порты <1024 под юзером: `sudo setcap cap_net_bind_service=+ep <bin>` прямо на бинарь —
   этого ДОСТАТОЧНО для user-unit. НЕ добавлять AmbientCapabilities/CapabilityBoundingSet
   в юнит: user-mode systemd их не применяет, юнит падает в exit 218-loop.
   2026-08-26: удаление обеих строк из paranoidx-smp/xftp (setcap уже стоял на бинарях)
   мгновенно вылечило «activating»-цикл. Ранний совет здесь про Ambient был ОШИБКОЙ.
5. Юниты: `~/.config/systemd/user/paranoidx-smp.service` и `paranoidx-xftp.service`,
   enable --now после остановки docker-контейнеров.
Fingerprint серверов при миграции НЕ меняется (те же ключи) — клиенты не замечают.

## ПОРТОВАЯ КАРТА после миграции (согласована 2026-08-26)
- smp-server: ТОЛЬКО :5223 (torrc `HiddenServicePort 5223 → 127.0.0.1:5223`)
- xftp-server: ТОЛЬКО :5225 (torrc `HiddenServicePort 443 → 127.0.0.1:5225`)
- Нода/дашборд/API: :18000 (torrc auditor+dashboard `80 → 127.0.0.1:18000`)
- :8000 зарезервирован под icecast; :8080 отдан llama-server (--port 18081 в юните,
  чтобы не драться с нодой); SuperGuard живёт на 3000/3001, mediamtx на 8888-8890.
- Конфликт портов smp/xftp за :443 (встроенный web smp) лечится комментарием
  `https = 443` в native/smp/etc/smp-server.ini — иначе «Address already in use».

## ТРОЙНОЙ-ТОР и кто держит :9050 (разгадка 2026-08-26, корень всех «0x01»)
На хосте жили: системный дебиановский tor@default (голый клиент, держал :9050),
докерный ParanoidX-tor (зомби без портов), наш нативный с SocksPort 0.
Все onion-тесты через socks5 :9050 уходили в ЧУЖОЙ тор с чужими цепями → 0x01.
Диагностика владельца сокета: /proc/net/tcp hex-порт (9050=235A!) + inode-поиск
по /proc/*/fd — процесс под чужим uid невидим для ss -tlnp, но inode виден.
Фикс: torrc-server `SocksPort 127.0.0.1:9050`; осталось стопнуть tor@default +
docker-тор, рестарт нативного. Урок: прежде чем хоронить цепь — проверь, ЧЕЙ
сокет прозваниваешь; ss без -p показывает только половину правды.
Coturn и глушение docker-стека — осталось на следующую сессию.
