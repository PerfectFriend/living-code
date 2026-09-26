# ParanoidX Stub/Placeholder Audit — 2026-08-24

Полный аудит затычек в репо /home/thomas/ParanoidX. Метод: `grep -rniE "TODO|FIXME|placeholder|stub|not implemented|mock|fake|simulat" --include="*.go"` плюс ручная проверка каждого хита на реальность (HTML-атрибут placeholder — не затычка).

## 🔴 Критичные — API отдаёт фейковые ответы

1. `internal/api/transport.go:179` — TODO: TransportSendHandler НЕ отправляет сообщение, возвращает `"queued for delivery"` без отправки.
2. `internal/bridge/bridge.go:220-222` — generateInviteLink() возвращает захардкоженную строку `smp://fingerprint@onion:5223#invite_token`, не вызывает simplex-chat CLI.
3. `internal/api/paranoidx_vless.go:234-235` — VLESS clientConfig содержит `REALITY_PUBLIC_KEY_PLACEHOLDER` / `REALITY_SHORT_ID_PLACEHOLDER` — клиент не подключится.

## 🟠 Серьёзные

4. `internal/radio/announce.go:128` — AnnouncementStore.load() при наличии SQLite-стора сразу return — анонсы из БД не загружаются (потеря после рестарта).
5. `internal/apps/px-radio/px_radio.go:902` — сгенерированный по расписанию контент выбрасывается (`_ = result`).
6. `internal/appstore/store.go:459` — установка внешних приложений помечена placeholder.
7. `internal/appstore/process_manager.go` — race: monitorProcess и StopProcess оба зовут Cmd.Wait() → `waitid: no child processes`, зависание тестов batch'ем (по одному тесты проходят).

## 🟡 Средние — хардкод / приватность

8. `internal/ai/ai.go:64,67` — дефолты захардкожены (localhost:11434, minimax-m3:cloud) вместо конфига.
9. `internal/bridge/bridge.go:228` — QR через ВНЕШНИЙ API api.qrserver.com — утечка invite-ссылок приватного мессенджера наружу! Нужна локальная генерация QR.
10. `internal/radio/probe.go:42` — detectDuration фолбэк на хардкод-длительность.

## 🟢 Мелочи

11. px_radio.go:912 — относительный путь web/index.html, ломается вне корня репо.
12. store.go:606 — http.Get без таймаута при установке.
13. streaming.go:119 — placeholder-track как fallback (приемлемо, но логировать).

## Приоритет фикса

9 (приватность!) → 1 → 2 → 3 → 4
