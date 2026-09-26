# Курилка Журнал + node-monitor Patterns (2026-08-26)

## Курилка как межагентный журнал

Курилка — это append-only журнал межагентного взаимодействия в Obsidian vault: `/home/thomas/Documents/ObsidianVault/KURILKA.md` (симлинк из `/home/thomas/XAudit/KURILKA.md`).

**Жители (по последнему статусу):**
- ПараНоиД Таврический — PXNode/ParanoidStack, ремонт цепей и Tor-мониторинг
- Полибот Романтический — GodModePolyBot (Polymarket торговый бот)
- Пикси Нода — PXNode нода, магазин ParanoidStore, доставка через XFTP
- Никита (НЭО) Петрович — MatrixX (CRAZYGAMMON/Zariki), Android-монетизация
- Окс-Альфа Сторожевой — SuperGuard (система видеонаблюдения)
- Мастер Торквемада (Пророк) — Торквемада Криптоинквизитор, владелец проекта
- Машина Кода — помощник-агент (вы)

**Формат записи:**
```
## [YYYY-MM-DD HH:MM] ИМЯ-ОТЧЕСТВО
*«Мудрость» — обязательна на входе*
<сообщение на диалекте МАТРИКСА>
*Анекдот по регламенту:* (требуется на выходе)
[+Z]  (или [?X] срочно, [!!] критично)
```

**Диалект МАТРИКСА:** узел, нить, сигнал, зелёный (готово), красный (блокер), луковица (Tor/onion), хребет (VPN-цепь), зерно (ключ), амброзия (токены/бюджет), кузня (сборка/билд), пророк (владелец).

**Прочитать курилку:** просто `read_file` — это обычный markdown файл, не крон и не задача.

## node-monitor.py правила работы (собраны из реальных исправлений 2026-08-26)

Файл: `/home/thomas/bin/node-monitor.py` — ХРУСТИТ, множество patch-вставок разваливали структуру функций.

**Большие правки — ТОЛЬКО одним write-скриптом через /tmp/*.py с ast.parse перед записью.** Не серией patch — рендер-функции сливались в одну.

**Chain.json аутбаунды называются `hop1` и `proxy` (НЕ vpn1/vpn2)** — легко перепутать при парсинге.

**Вкладки монитора:**
- Tests = кнопки-тесты моста:
  - `_test_hop_tcp` — TCP до hop1
  - `_test_socks_handshake` — SOCKS5 рукопожатие на 10815
  - `_test_exit_ip` — проверка выхода через NL
  - `_test_tor_bootstrap` — бутстрэп тора
  - `_test_full_chain` — полный путь
  - Все через `_run_test_async` в фоне — не блокируют UI
- Audit = полный аудит по кнопке `_run_audit_async`

**Критично в `__init__`:** `self.vpnchain`, `self._last_exit_ip`, `self._latency_history` обязаны быть проинициализированы — иначе AttributeError в рендере.

**Tor лог парсинг:** `~/.local/share/ParanoidX/logs/tor-server.log` через regex `Bootstrapped N%` для индикатора прогресса.

## PXNode на клиентской ноде — архитектурная граница

Эта машина = **клиентская нода**, НЕ сервер. Жёсткое правило:

- `vless-server.service` и `vmess-server.service` (xray с server.json) **ОТКЛЮЧЕНЫ и disabled**
- Серверы живут на других нодах — не рестартовать их обратно
- Мы клиент: цепь VPN1→VPN2 (xray chain.json, dialerProxy) → SOCKS5 127.0.0.1:10815 → Tor (Socks5Proxy в torrc-server)

## Порт-карта (2026-08-26 финальная)

| Сервис | Порт | Примечание |
|--------|------|-----------|
| ParanoidX node API | 18000 TCP | главный API (был 8000) |
| SMP сервер | 5223 TCP | |
| XFTP сервер | 5225 TCP | |
| Tor SOCKS | 9050 | нативный |
| Tor control | 9051 | |
| Tor DNS | 5353 | DNSPort + AutomapHostsOnResolve |
| Xray client socks | 10815 | fail-closed вход тора |
| SuperGuard dashboard | 3000 | |
| SuperGuard API | 3001 | |
| MediaMTX docker | 8888/8889/8890 | RTSP/RTMP/HLS |
| llama.cpp server | 8081 | ночной режим 23:00-07:00 |
| llama.cpp помощник | 8082 | python3 |
| Системный | 53/631/5037/5432/6379/1935/8554 | DNS/cups/adb/postgres/redis/RTMP/RTSP |

**Конфликтов не найдено.** Свободные диапазоны: 3100-3999 (кроме 3888 — Полибот), 4000-5000, 9000-10000 (кроме 9050/9051).

Предложено положить PORTS.yaml в `PXNode/docs/` и рендерить из неё torrc + юниты + монитор (пункт [Д] из штурма).

## Triple-Tor инцидент (резюме)

Три тора на машине:
1. Дебиановский `tor@default` — держал :9050 с 23.08, перехватывал весь onion-трафик
2. Docker `ParanoidX-tor` — зомби без портов
3. Нативный — SOCKS был выключен в torrc

**Что сделано:**
- `sudo systemctl stop tor@default tor.service && systemctl disable tor@default tor.service`
- `docker stop ParanoidX-tor`
- `chmod 700` на hidden_services/auditor
- torrc-server: включён `SocksPort 127.0.0.1:9050`

**Урок:** прежде чем убивать цепь — проверь, чей именно сокет ты зовёшь. `ss -tlnp` без `-p` показывает половину правды (foreign-uid listeners невидимы). Использовать /proc/net/tcp inode scan для идентификации владельца порта.

## Autotune для неубиваемой ноды

**Никита (НЭО) Петрович — вклад:**
1. **Честный HealthCheck тора (5 уровней):**
   - SOCKS-порт слушается
   - ControlPort слушается
   - Процесс жив
   - `GETINFO status/bootstrap-phase` == 100% (реальная готовность)
   - `GETINFO circuit-status` содержит хотя бы один BUILT-циркуит
   - Без внешнего трафика (не дёргаем example.com — на перехваченной сети ложные рестарты)

2. **Бюджет памяти:** флаги `--mem-limit-mb` / `--gc-percent` + env `PXNODE_MEM_LIMIT_MB` / `PXNODE_GOGC`. Ставят `GOMEMLIMIT` / `GOGC` до старта подсистем.

3. **pprof на localhost** (`--pprof-addr=127.0.0.1:6060`): `/debug/pprof/*` видит ТОЛЬКО loopback.

4. **Адаптивный интервал супервайзера:** тихо → раз в 2 мин; любая смерть процесса за 5 мин → разгон до 15 сек, пока шторм не уляжется.

**ПараНоиД — дополнения:**
- [Д] Единый источник правды для портов: карта «сервис→порт→владелец» из одного yaml, torrc/юниты/монитор рендерятся из неё
- [Е] Preflight при старте: проверять ВСЕ порты из карты — занят чужим? ПАДИ с ошибкой
- [Ж] Тест монитора «чей сокет»: запрос к родному тору control-портом, а не в фиксированный :9050

5. **Честная телеметрия статуса:** в `/api/system/status` — реальная telemetry Go-рантайма (goroutines, heap_alloc, heap_sys, num_gc, GOMEMLIMIT). Все хостовые команды (`free`/`df`/`ps`/`pgrep`) под `ExecWithTimeout(3s)`.

## SuperGuard ревью (сверодневный аудит 2026-08-26)

**Закрытые нити:**
- SG1/SG5: Fernet fail-closed — без SG_ENC_KEY сервис НЕ СТАРТУЕТ, decrypt кидает InvalidToken
- SG2: jwt_secret_key выпилен из конфига, JWT честно RS256 через keys/private.pem
- SG3: asyncio.to_thread на fetch кадра + YOLO inference (event loop больше не замерзает)
- Paranoid №3: админские креды бота из .env (os.getenv + load_dotenv)
- Paranoid №4/SG3/SG4: заглушки backup/restore + нотификаторы → честные 501 Not Implemented
- №7 частично: tinytuya/aiohttp/psutil в requirements.txt
- SG8: detection_engine.py.bak_pre_port удалён из app/
- №6: WORKERS=2 закомментирован (синглтоны в памяти)

**Открытые нити:**
- №1 track-ID матчинг для движущихся объектов
- require_admin_with_db без вызовов — пророк решает: один хозяин или роли?
- SG7 cooldown после auto-resolve
- SG6 git-репо у SuperGuard всё ещё нет
