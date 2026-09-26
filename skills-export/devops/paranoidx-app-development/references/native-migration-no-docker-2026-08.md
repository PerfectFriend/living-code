# Миграция ParanoidX-стека с Docker на натив (2026-08-25)

Владелец подтвердил: докер в ParanoidX подлежит полному выводу — всё должно работать
нативно в ~/ParanoidX. Немотрон ранее отчитался «докера больше нет», а реально стек
(SMP/XFTP/coturn/tor) жил в контейнерах из ~/ParanoidX/docker. Урок: не верить отчётам
о «снесённом докере» — проверять `docker ps`.

## Проверенная процедура миграции SimpleX-серверов (smp + xftp)

1. **Бинарники** из контейнеров:
   `docker cp ParanoidX-smp-server:/usr/local/bin/smp-server ~/ParanoidX/bin/`
   `docker cp ParanoidX-xftp-server:/usr/local/bin/xftp-server ~/ParanoidX/bin/`
2. **Конфиги и данные** (внимание: разные пути!):
   - SMP: `/etc/opt/simplex` + `/var/opt/simplex`
   - XFTP: `/etc/opt/simplex-xftp` + `/var/opt/simplex-xftp` (НЕ /etc/opt/simplex!)
3. **Симлинки** (SimpleX жёстко ищет /etc/opt/...):
   `sudo ln -sfn ~/ParanoidX/native/smp/etc /etc/opt/simplex` (и т.д. для 4 путей)
4. **Порты <1024**: setcap на бинарь НЕ выживает под systemd — юниту нужны
   `AmbientCapabilities=CAP_NET_BIND_SERVICE` + `CapabilityBoundingSet=CAP_NET_BIND_SERVICE`.
5. **Юниты**: ~/.config/systemd/user/paranoidx-{smp,xftp}.service, enable --now
   ПОСЛЕ остановки docker-контейнеров (конфликт портов 5223/443).
6. Fingerprint серверов не меняется (ключи те же) — клиенты не замечают переезда.

## Статус на конец сессии
- ✅ smp-server и xftp-server: нативные systemd-юниты active
- ⏳ coturn: ещё в докере
- ⏳ docker-tor дубль: НЕ заглушен (ParanoidX-tor держит SOCKS :9050/DNS :5353,
  systemd paranoidx-tor-server держит ControlPort :9051 — race condition дескрипторов HS)
- ⏳ superguard-* (postgres/redis/mediamtx): в докере ОСТАЮТСЯ по решению владельца

## Дубль тора — главный найденный баг
Два тора с одинаковыми HS-ключами публикуют разные дескрипторы → флюктуации
onion-доступности (0x01/0x05). Диагностика: `ss -tlnp` без процесса у :9050 =
слушатель в другом netns → искать `docker ps | grep tor`.