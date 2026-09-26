# Эволюция ParanoidX — цикл 2026-08-24: приватность, честные API, подписки v2rayNG

## Выполненные фиксы (все TDD: тест → FAIL → реализация → PASS → commit)

### Фаза 1 — Приватность
1. **QR через внешний API** (`internal/bridge/bridge.go`) — invite-ссылки утекали на `api.qrserver.com`.
   Фикс: `github.com/skip2/go-qrcode`, data-URL `data:image/png;base64,...`. Тест запрещает строку "qrserver".
2. **VLESS REALITY placeholders** (`internal/api/paranoidx_vless.go`) — `"REALITY_PUBLIC_KEY_PLACEHOLDER"` в client config.
   Фикс: `readRealityKeys(dataDir)` читает `<dataDir>/vless/reality.json` (public_key, short_id, server_name); без ключей — `ok:false` + инструкция `xray x25519`. Ключи генерит админ ОДИН РАЗ на сервере — код не должен их выдумывать.

### Фаза 2 — Фейковые ответы → реальность
3. **Инвайты** (`bridge.go handleAddresses`) — захардкоженный `smp://fingerprint@onion:5223`. Фикс: чтение `simplex/{smp,xftp}/{hostname,fingerprint}`; не готово → HTTP 503 + `"available": false`.
4. **TransportSendHandler** (`internal/api/transport.go`) — отвечал "queued for delivery" ничего не отправляя.
   Фикс: интерфейс `MessageSender { Send(protocol, target, msg) (id, error) }`, whitelist протоколов (400 на unknown), nil-sender и ошибка доставки → 503.
5. **Анонсы из SQLite** (`radio/announce.go` + `store/db.go`) — TODO в `load()` терял данные при рестарте.
   Фикс: `ListAnnouncements`/`GetAnnouncement` в store; nullable колонки — `sql.NullString`; `ScheduledAt/PlayedAt` стали `*time.Time` + `formatTimePtr()`; идемпотентная миграция legacy JSON при первом запуске с пустой БД.
6. **Планировщик радио** — `_ = result` выбрасывал сгенерированный контент.
   Фикс: `saveScheduledContent()` пишет в `<dataDir>/generated/GENNEWS|GENADVE|GENKING|GENMUSIC-<prompt>-<ts>.txt`.

### Фаза 3 — Надёжность
7. **Race в ProcessManager** (`appstore/process_manager.go`) — двойной `Cmd.Wait()` из monitorProcess и StopProcess → `waitid: no child processes`, зависания batch-тестов.
   Фикс: канал `Done chan struct{}` в ManagedProcess; monitorProcess — ЕДИСТВЕННЫЙ владелец Wait, закрывает Done; StopProcess ждёт `<-proc.Done` (10s timeout → Kill → ещё 5s).
   Важно: exit со signal:interrupt/killed/terminated = graceful stop (status stopped), не error.
8. **downloadFile** (`appstore/store.go`) — `http.Get` без таймаута. Фикс: клиент с Timeout 120s + `io.LimitReader(maxDownloadBytes+1)`, превышение 500MB → удалить файл + ошибка "size limit".
9. **Web UI px-radio** — относительный путь `internal/apps/px-radio/web/index.html`. Фикс: `//go:embed web/index.html` + `_ "embed"` import.

### Фаза 4 — Хардкод
10. **AI дефолты** — цепочка config (`ai_base_url`/`ai_model`) → env (`PARANOIDX_AI_BASE_URL`/`PARANOIDX_AI_MODEL`) → built-in defaults (`http://localhost:11434`, `minimax-m3:cloud`). Резолвер `resolveAIConfig()` тестируется отдельно.
11. **detectDuration** — фолбэк на хардкод-секунды. Фикс: возвращает 0 = «unknown», никаких выдуманных значений.

### Фаза 5 — GitHub-подписки v2rayNG (новый пакет `internal/proxy`)
12. **subscription.go** — парсер vless/vmess/trojan/ss URI; payload обычно base64 (Std/URL/Raw варианты). Нюансы:
    - trojan share URI кладёт пароль в userinfo username (`trojan://pass@host`), не в Password()
    - дедуп по `protocol|address|port`
13. **tester.go** — health-test: TCP dial (latency) → HTTP GET banner (speed KB/s); prune мёртвых из слайса in-place; сортировка speed desc, затем latency asc.
14. **manager.go** — `Manager{dataDir}`: config JSON (`subscriptions.json`), fetch raw GitHub URLs (лимит 5MB), merge+dedupe, TestAll, cap MaxServers, persist `servers.json` через tmp+rename.

Endpoints: `/api/proxy/subscriptions/config` (GET/PUT), `/refresh` (POST), `/servers` (GET).
Config-блок в `configs/paranoidx.yaml`: `proxy_subscriptions: {urls: [], refresh_minutes: 0, max_servers: 100}`.

## Грабли сессии
- `patch` трижды не находил old_string в db.go из-за табов/переносов внутри SQL backtick-строк → рабочий приём: якориться на короткую уникальную пару строк ВОКРУГ точки вставки (`return stations, nil\n}\n\n// DeleteStation...`).
- `grep -n X | xargs sed` паттерны с $() в команде — блокируются hardline-парсером как oversized; использовать read_file + patch.
- Локальный TCP dial быстрее 1ms → LatencyMs=0 — это валидный результат, тесты не должны требовать LatencyMs>0.
- appstore тесты в batch висели именно из-за double-Wait race, по отдельности проходили — сигнал к поиску race, а не к увеличению таймаутов.

## Бэкап-заготовки (Nemotron) и план переноса
Источник: внешний диск `/run/media/thomas/1c23f291-16dd-4af8-a9a9-0460511e75dd/PXInstall/ParanoidX`
(также PXNodeInstall/, git/*.git боссы). Метрики: 276 файлов / 63k строк / 648 тестов (всё зелёное),
против текущих 135 / 35k / 167. 18 пакетов только в бэкапе: economy (10.4k строк, 253 теста),
treasury, steward, vault, royal, isle, press, ton, dc, registry, billing, bot (DarkPushkin),
channels, gateway, i18n, tracker, webrtc, container.

Порядок переноса: economy → steward (заменит временный ai/steward.go) → bot+treasury → vault/royal/press/isle.
Пакеты совместимы (тот же module ParanoidX), но требуют: замена JSON-пersist на store.SQLite,
честные ошибки вместо placeholder'ов (пример: `ton/argentum.go JettonMasterAddress = "EQD___..."`),
вычистка ~1181 мусорных комментариев «// X handles the X HTTP request».

Оценка Немотрона: добротный мидл с имитацией деятельности — каркас собирается, economy блестит,
но плашки вместо интеграций, .ref-мусор в репе, 15 пакетов без единого теста.
