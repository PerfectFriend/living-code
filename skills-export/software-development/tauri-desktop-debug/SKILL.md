---
name: tauri-desktop-debug
description: Debug Tauri 2.x desktop app window not showing content
---
# Отладка и аудит Tauri 2.x десктоп-приложения

Используйте когда: окно показывает ошибку подключения, пустой экран, лог разворачивается на всё окно, команды `invoke` не работают, или требуется проверить и прокомментировать код.

## Чек-лист (выполнять по порядку)

### 0. Какой бинарь реально запущен — проверяйте процесс, а не конфиги
- Launch-пути расходятся: .desktop `Exec=`, `BIN=` в launch-скрипте, systemd `ExecStart=` и `~/.local/bin` могут указывать на РАЗНЫЕ копии бинаря в разных build-cache директориях. Узнать, что запущено: `readlink /proc/$(pgrep -x <app>)/exe`.
- Перезапись бинаря, который выполняет живой процесс, падает с `Text file busy` — сначала `systemctl --user stop <units>` + `kill <pid>`, потом `cp`.
- После переустановки: repoint ВСЕХ launch-путей на инсталлированный бинарь, `systemctl --user daemon-reload`, рестарт юнитов, и снова проверьте `/proc/<pid>/exe`.

### 0a. Headless-визуализация под Xvfb (окно «чёрное» или «не создаётся»)
- Tray-only приложение вызывает `window.hide()` в `setup` — под Xvfb трея нет, окно НЕ маппится даже с `visible:true`: `xwininfo -root -tree` покажет `0 children`, а «×» в центре кадра — курсор root-окна Xvfb, а не UI.
- Скриншот: `Xvfb :99 -screen 0 1600x1000x24 &` затем `ffmpeg -y -f x11grab -video_size 1600x1000 -i :99 -frames:v 1 shot.png` (не `import`/`PIL ImageGrab` — они или сломаны, или падают с X error 8 на Xwayland); читать скриншот через vision_analyze.
- На реальной Wayland-сессии X-grab корня :0 НЕ показывает native Wayland-окна — чёрный кадр там ни о чём не говорит.

### 1. Разделите бэкенд и фронтенд
- Проверьте, что бэкенд (nexxusd, API сервер) работает и порт открыт: `ss -tlnp | grep 4010`
- Проверьте API напрямую (curl/websockets), минуя Tauri: `cargo run --bin test-api-client`
- Если бэкенд отвечает — проблема в desktop-обёртке, а не в API.

### 1a. Отличите ошибку webview от ошибки бэкенда
- Сообщение вида «Could not connect to localhost: Connection refused» на белом экране — это страница-заглушка самого webview (Chromium/WebKit), а не текст вашего приложения: значит не загрузилась сама страница, а не отвечает API.
- Проверьте, что ассеты вшиты в бинарь: `strings <binary> | grep -c '<title из index.html>'` — ноль совпадений означает, что фронтенд не встроен.
- `build.devUrl` присутствует в строках release-бинаря всегда — сам по себе это не признак того, что страница грузится по нему; devUrl используется только в dev-сборке.
- Фронтенд пересобран, а бинарь — нет: ассеты вшиваются на этапе сборки Rust, поэтому после `npm run build` нужно пересобрать приложение и перезапустить процесс, иначе в окне останется старая версия интерфейса.

### 1b. Прочитайте ошибку с экрана пользователя, а не по догадкам
- Сделайте скриншот рабочего стола и прочитайте текст через vision: так видно, что реально в окне, и отличается ошибка приложения от заглушки браузера.
- KDE Plasma (Wayland):
  ```bash
  export XDG_RUNTIME_DIR=/run/user/$(id -u)
  export DBUS_SESSION_BUS_ADDRESS=unix:path=$XDG_RUNTIME_DIR/bus
  export WAYLAND_DISPLAY=wayland-0
  spectacle -b -n -f -o /tmp/shot.png
  ```
- `gnome-screenshot` и `org.gnome.Shell.Screenshot` под Plasma недоступны — используйте `spectacle`.

### 2. Проверьте frontendDist в tauri.conf.json
- Путь должен быть относительным к папке с `tauri.conf.json`
- Неверно: `"../src-tauri/gen"` (выходит на уровень выше)
- Верно: `"src-tauri/gen"` (если gen находится рядом с tauri.conf.json)
- Проверьте, что файлы существуют: `ls -la src-tauri/gen/index.html`

### 3. В Tauri v2 ассеты встраиваются уже при plain `cargo build` — но `npm run build` надо запускать вручную
- В Tauri v2 `frontendDist` встраивается в бинарь на этапе `build.rs` при обычном `cargo build --release` — отдельный `cargo tauri build` для самого встраивания НЕ нужен (он нужен только для инсталляторов/бандлов).
- НО plain `cargo build` НЕ выполняет `beforeBuildCommand` — `npm run build` (генерация `src-tauri/gen`) запускается вручную ДО `cargo build --release`, иначе в бинарь уйдёт старый `gen/`.
- Проверка, какой бандл вшит: имя ассета хэшированное — сравнить `ls src-tauri/gen/assets/index-*.js` с `strings <release-binary> | grep -o 'index-[A-Za-z0-9_-]*\.js'`, и `grep -c "<новый-ui-символ>" src-tauri/gen/assets/index-*.js` ≥ 1. `strings` показывает Rust-символы и имя ассета, но НЕ содержимое JS (в release ассеты сжаты) — по нему нельзя судить о свежести фронтенда.

### 4. Проверьте дисплей (Linux)
- Wayland: `export WAYLAND_DISPLAY=wayland-0` (найти сокет: `ls /run/user/$(id -u)/wayland-*`)
- X11: `export DISPLAY=:0` + `export XAUTHORITY=<путь к .Xauthority>`
- Без дисплея окно не создастся.

### 5. Читайте логи САМИ, не просите пользователя
- Запустите приложение с перенаправлением вывода: `./target/release/app 2>&1 | tee /tmp/app.log`
- Прочтите `/tmp/app.log` — пустой файл означает, что Rust-код не упал, проблема на стороне фронтенда/WebView
- F12 в окне Tauri не открывает консоль браузера — используйте терминал.

### 6. Проверьте CSS на незакрытые скобки
- Пропущенная `}` в любом правиле ломает все последующие стили до конца файла.
- Симптом: `.log-wrap` (или любой другой блок) не применяет `max-height`, `overflow-y`, и элемент разворачивается на весь экран.
- Исправление: найдите пропущенную `}` перед сломанным блоком.
- Проверка: открыть dev-инструменты браузера (не F12 в окне Tauri — через терминал) и посмотреть, какие правила применяются.

### 7. Проверьте WebSocket close frame
- Клиент и сервер должны посылать `close()` после каждого JSON-RPC ответа.
- Клиент (Rust): `sender.close().await` после получения ответа.
- Сервер (Rust): `ws_sender.close().await` после отправки ответа.
- Без этого сервер пишет в лог: `WebSocket protocol error: Connection reset without closing handshake` — запросы проходят, но логи замусорены.
- **Close-фрейм от клиента ОБЯЗАТЕЛЬНО маскировать** (RFC 6455: любой кадр client→server несёт 4-байтовую маску): кадр `0x88 0x80 m0 m1 m2 m3`. Немаскированный `0x88 0x00` заставляет сервер логировать `Received an unmasked frame from client` на каждый health-check — спам в логе демона.

### 8. Проверьте Tauri команды
- Каждая async-функция-команда нуждается в атрибуте `#[command]`, иначе `generate_handler!` не найдёт её.
- `.map_err()` цепляется только после `.await` — нельзя вызывать на недождённом future.
- `main.js` должен импортировать `invoke` из `@tauri-apps/api/core` и подключаться как `<script type="module">`.

### 9. Проверьте tauri.conf.json
- Поле `category` должно быть валидной категорией bundle (например, `Utility`), `Network` вызовет ошибку `invalid category` при сборке.
- `frontendDist` — относительный путь к папке с `tauri.conf.json`.

## Типичные ошибки и исправления
| Симптом | Причина | Исправление |
|---------|---------|-------------|
| Окно с `Connection refused` | frontendDist неверен или фронтенд не собран | Исправить путь в tauri.conf.json, `npm run build`, `cargo tauri build` |
| Белый экран со страницей-ошибкой webview «Could not connect to localhost: Connection refused» | Сама страница не загрузилась (origin/ассеты), при этом API может отвечать | Проверить вшитые ассеты (`strings`), `build.frontendDist`, origin страницы; не искать причину в бэкенде |
| Пустое окно, ошибок нет | WAYLAND_DISPLAY не установлен | `export WAYLAND_DISPLAY=wayland-0` |
| Под Xvfb окно не маппится / чёрный кадр с «×» по центру | Tray-only app: `window.hide()` в `setup`, трея под Xvfb нет (`xwininfo -root -tree` → 0 children); «×» — курсор root-окна | Для визуальной проверки нужен show-путь (tray-событие или тест-сборка с `window.show()`); скриншот — `ffmpeg -f x11grab`, не `import` |
| Пользователь видит старый UI после «пересборки» | Запущен другой бинарь: .desktop/launch/systemd указывают на старую копию в другом build-cache dir | `readlink /proc/$(pgrep -x <app>)/exe`; repoint всех путей на инсталлированный бинарь; перезапись запущенного файла — `Text file busy`, сначала kill |
| Окно не создаётся | DISPLAY/XAUTHORITY не установлены (X11) | `export DISPLAY=:0; export XAUTHORITY=...` |
| `invoke` не определен | `import { invoke } from '@tauri-apps/api/core'` отсутствует в main.js | Добавить импорт, сделать `<script type="module">` |
| Окно показывает offline, поля пустые, хотя API отвечает | CSP не разрешает WebSocket подключение к локальному API | Добавить `connect-src 'self' ws://127.0.0.1:*` в `security.csp` в `tauri.conf.json` |
| UI рисуется полностью, но ВСЕ кнопки мёртвые, хотя бэкенд здоровый | CSP `connect-src` не разрешает схемы Tauri IPC — тогда CSP отклоняет каждый `invoke()` | `connect-src` обязан содержать И `ws://127.0.0.1:*`, И `tauri://localhost http://tauri.localhost ipc:`; проверить вшитую политику: `strings <бинарник> \| grep -c 'tauri://localhost'` ≥ 1 |
| Лог разворачивается на весь экран | Пропущена `}` в CSS перед `.log-wrap` | Добавить закрывающую скобку в style.css |
| `WebSocket ... Connection reset without closing handshake` | Нет `close()` после ответа WebSocket | Добавить `sender.close().await` / `ws_sender.close().after` |
| `generate_handler!` не видит функцию | Отсутствует `#[command]` на async-функции | Добавить `#[command]` над каждой командой |
| `.map_err` не найден на future | Вызов без `.await` | Написать `.await.map_err(...)` |
| Ошибка `invalid category` при сборке bundle | Неверное значение `category` в tauri.conf.json | Заменить на валидное, например `Utility` |

## Правила аудита и комментирования

### Полный аудит кода (перед утверждением «работает»)

1. **Тесты:** `cargo test --workspace` — все должны пройти.
2. **Clippy:** `cargo clippy --workspace --all-targets -- -D warnings` — 0 предупреждений.
3. **Сборка:** `cargo tauri build` — сборка успешна, бандлы создаются.
4. **Pроверка API:** `cargo run --bin test-api-client` — все методы JSON-RPC отвечают.
5. **Проверка оконного приложения:** запуск с `WAYLAND_DISPLAY=wayland-0` (Wayland) или `DISPLAY=:0` (X11), окно открывается без ошибок.

### Комментирование кода

- Каждый публичный метод, структура, константа и модуль получает doc-комментарий: что делает, зачем, какие ограничения, какая формула/путь используется.
- Комментарии пишутся на русском языке.
- Не используйте глобальные `#![allow(dead_code)]` / `#![allow(unused_imports)]` — оставляйте точечные `#[allow(dead_code)]` только на публичных API-методах, используемых в тестах.
- Каждая секция CSS получает комментарий-заголовок `/* ===== Название секции ===== */`.
- Каждая JavaScript-функция получает комментарий: назначение, параметры, возвращаемое значение, ошибки.
- Каждая Rust-функция-команда Tauri получает `#[command]` и doc-комментарий.

### Валидация пользовательского ввода

- Hex-строка: проверяйте `/^[0-9a-fA-F]*$/`, чётную длину, непустоту — перед отправкой в Tauri команду.
- Если nexxusd не запущен, каждая Tauri команда вернёт ошибку `Connection refused` — отображайте в логе с подсказкой запустить nexxusd.

### Auto-refresh

- Защищайте интервалы `clearInterval()` перед `setInterval()`, чтобы не плодить дубли.

### Правило

Если окно Tauri показывает ошибку подключения, а API отвечает при прямом тесте — проблема в 99% случаев в `frontendDist`, способе сборки или `connect-src` в CSP, а не в бэкенде.

Если симптом пережил фикс — не повторяйте ту же гипотезу: выпишите слои (процесс → порт → артефакты сборки → интеграция с DE: иконки, `.desktop`, systemd → скриншот реального UI) и проверьте каждый своим доказательством.

Если элемент не применяет стили (например, лог не ограничен по высоте) — в 99% случаев пропущена закрывающая скобка `}` в CSS выше по файлу.
