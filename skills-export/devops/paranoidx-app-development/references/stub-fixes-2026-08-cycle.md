# Дестаб-паттерны ParanoidX — цикл фиксов 2026-08 (фазы 1–2 плана эволюции)

Проверенные на практике паттерны устранения затычек из аудита. Каждый фикс прошёл TDD: тест → FAIL → реализация → PASS → commit.

## Принцип «честного отказа»

Любой API-эндпоинт, которому не хватает конфига/инфраструктуры, обязан возвращать ошибку (400/503 с объяснением), а НЕ фейковые данные под видом реальных. Тест-гарант: ответ никогда не содержит строку "PLACEHOLDER".

```go
reality := readRealityKeys(vlessDataDir)
if reality == nil {
    writeJSON(w, map[string]any{"ok": false,
        "error": "REALITY keys not configured — generate with 'xray x25519' ..."})
    return
}
```

## Приватность: никаких внешних API для приватных данных

QR-коды инвайт-ссылок генерировать ТОЛЬКО локально (`github.com/skip2/go-qrcode`, data-URL). Внешний qrserver.com = утечка инвайтов. Тест проверяет отсутствие "qrserver" в выводе и валидность base64.

## Инвайты SimpleX — из файлов, не из строки

Адреса строить из `<dataDir>/simplex/{smp,xftp}/{hostname,fingerprint}` (те же файлы, что читает `SimplexManager.GetSMPAddress`). Не готово → 503 + `"available": false`. Хардкод `smp://fingerprint@onion:5223` — запрещён, grep-проверка в тесте.

## Реальная отправка сообщений через интерфейс

```go
type MessageSender interface {
    Send(protocol, target, message string) (messageID string, err error)
}
func TransportSendHandlerWith(sender MessageSender) http.HandlerFunc
```
Валидация протокола через whitelist (`knownProtocols`) → 400; sender==nil → 503; ошибка доставки → 503. Unit-тесты на fake-sender, без поднятия транспорта.

## Анонсы: SQLite persistence (radio ↔ store)

Два разных типа `radio.Announcement` и `store.Announcement` — обязательны конверторы `toStoreAnnouncement`/`fromStoreAnnouncement`. Nullable времена: в store `*time.Time` + `formatTimePtr()` (nil → "" → NULL), при чтении `sql.NullString` + проверка `.Valid`. Загрузка при старте: если БД пуста — идемпотентная миграция из legacy JSON (SaveAnnouncement = INSERT OR REPLACE, повторный запуск не дублирует).

## Планировщик px-radio: контент сохраняется

Результат генерации писать в `<dataDir>/generated/GEN<NEWS|ADVE|KING|MUSIC>-<safe-prompt>-<unix>.txt`. Префикс GEN* маппится на TrackKind. `_ = result` — запрещено.

## ProcessManager: единственный владелец Wait()

Race: monitorProcess И StopProcess звали `Cmd.Wait()` → `waitid: no child processes`, зависание тестов в batch. Фикс:
- `ManagedProcess.Done chan struct{}` закрывается monitorProcess через defer;
- StopProcess: Signal(os.Interrupt) → select { <-proc.Done / time.After(10s) → Kill } — НИКОГДА не зовёт Wait сам;
- ошибки Wait классифицировать: `errors.Is(err, os.ErrProcessDone)` / "no child processes" / "signal: interrupt" = штатное завершение, не crash.
Владелец паттерна: `internal/appstore/process_manager.go`.

## Верификация после каждой задачи

```bash
go build ./... && go vet ./...
go test <pkg> -count=1 -v          # пакетно, appstore отдельно (медленный)
grep -rn "PLACEHOLDER\|TODO" --include="*.go" internal/ | grep -v _test
```
