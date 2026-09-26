# PXNode Dashboard RC-эволюция — рабочие паттерны (сессия 2026-08-24)

Проверенные на живом сервере приёмы доведения дашборда до RC-кандидата.

## Версионирование RC

Единый источник версии: `internal/common/version.go`:

```go
package common
var BuildVersion = "1.0.0-rc1"
```

- Сборка с переопределением: `go build -ldflags "-X ParanoidX/internal/common.BuildVersion=..."`.
- `cmd/ParanoidX/main.go`: `buildVersion = common.BuildVersion` — НЕ дублировать строковые литералы версии по файлам (в проекте было 9 копий "C41-C60", все выпилены).
- Health endpoint отдаёт `"px-node-"+common.BuildVersion`.

## Панель самодиагностики (self-check)

Паттерн: фронтенд прогоняет N живых API-проб и рисует таблицу Подсистема/OK|FAIL/Детали.

Критично: каждая проверка должна использовать РЕАЛЬНЫЙ формат запроса эндпоинта.
Ловушка: `/api/onion/check` требует `?onion=&port=` — без параметров 400. Адрес брать из `/api/addresses` (см. ниже). Проверка «нет данных» = OK со сноской, а не FAIL.

## /api/addresses был заглушкой — реальная реализация

Читает `~/.local/share/ParanoidX/addresses.json` + обходит `tor/hidden_services/*/hostname`. Отдаёт карту `{smp, xftp, ice, dashboard, auditor, onion:{...}}`. Заглушки вида `WriteJSON(w, map[string]any{"addresses": []string{}})` — маркер незаконченной функции; аудит их находит через grep по литералам пустых коллекций.

## Дедупликация подписок

При импорте из нескольких источников один сервер приходит N раз. Дедупить по `host:port`, извлечённому regex `@\[?([^\]/?#]+)\]?:([0-9]+)`, в общей map на весь запуск fetch. Лимит на источник ~100 конфигов.

## Тестирование VPN-конфигов (реальное, не имитация)

- xray-family (vless/vmess/trojan/ss): временный xray (`xray run -c tmp.json`) c SOCKS inbound на свободном порту + outbound из URI; ping = время GET `https://www.gstatic.com/generate_204` сквозь прокси; speed = скачивание `speed.cloudflare.com/__down?bytes=2000000` до 5 сек.
- Reality/TLS параметры берутся из query URI (pbk/sid/sni/fp/flow); fingerprint по умолчанию "chrome".
- .ovpn: parse `remote host port` → TCP dial + чтение ответа.
- Полный цикл: test-all → удалить мёртвые (только `sub-*`/`imported-*`, свои файлы защищены) → ranking.json с сортировкой score = 10000 − latency_ms + speed_KBps.

**Реалия бесплатных подписок:** barry-far и подобные — массово мёртвые серверы (TCP открыт, туннель рвётся EOF). Инструмент честно показывает ❌; это правильное поведение, не баг.

## Go-файлы `_test.go` не участвуют в сборке

Файл с хендлерами, названный `config_test.go`, молча выпадал из продакшен-билда → `undefined: ConfigTestHandler`. Переименовать в `config_testing.go`. Симптом: функция есть в файле, grep находит, build не видит.

## Гигиена репо для RC

- Бинарник и `*.bak*/*.backup/*broken-backup*` — в .gitignore + `git rm --cached`.
- Бэкап-копии main.js дважды ломали сборку (перезапись вместо аппенда при многочастной записи файла). Правило: собирать большой файл одной операцией или аппендом с проверкой `node --check` после каждой части.

## Верификация дашборда вне браузера (Node-harness)

Node-скрипт с моками DOM (document/window/localStorage/history), глобальный fetch оборачивается на реальный сервер, токен из логина подставляется в D.token. Прогон всех страниц через `D.load(page)` + подсчёт innerHTML. Ловушки мока:
- `esc()` требует defineProperty textContent→innerHTML на createElement.
- `insertAdjacentHTML` отсутствует у простого объекта — добавить в mkEl.
- Ключ кэша элементов — селектор (`'#main'`), а не id.
- `process.exit(0)` обязателен, иначе polling-интервалы держат процесс.

## Обнаружение заглушек (для аудита)

grep-маркеры незавершённого кода:
- `WriteJSON(w, map[string]any{...[]string{}})` — заглушка-хендлер.
- Хардкод текста в HTML, который должен приходить из API (кейс: `<div id="user-role">Operator</div>` никогда не обновлялся JS).
- `exec.Command` с фиксированным путём `/home/thomas` — непереносимость.
