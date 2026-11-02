---
name: browser-automation
description: "Автоматизация браузера: agent-browser, CDP, профиль, X."
trigger: "Нужно автоматизировать браузер: зайти под пользовательской сессией (X/соцсети), скрейпить страницы, подключиться к Chrome через CDP, использовать agent-browser CLI."
---

# Автоматизация браузера (agent-browser + CDP + пользовательская сессия)

## Когда применять
- Нужно зайти на сайт под аккаунтом пользователя (X/Twitter, соцсети, форумы) и собирать данные
- Нужен браузер с сохранённой сессией/логином
- Скрейпинг того, что поисковики не индексируют (посты в X, закрытые ленты)

## Инструменты и где они лежат
- **agent-browser CLI** — НЕ в PATH! Путь: `~/AppData/Local/hermes/hermes-agent/node_modules/.bin/agent-browser`. Добавлять в начало команд:
  ```bash
  export PATH="$HOME/AppData/Local/hermes/hermes-agent/node_modules/.bin:$PATH"
  ```
- `agent-browser install` — скачивает Chrome for Testing в `~/.agent-browser/browsers/` (Windows: chrome-win64.zip)
- CDP напрямую: `curl http://127.0.0.1:9222/json` + `websocket-client` (ставить в venv, системный Python externally-managed):
  ```bash
  python3 -m venv /tmp/cdp-venv && /tmp/cdp-venv/bin/pip install websocket-client
  ```

## Основные воркфлоу

### A. Быстрый запуск своего automation-Chrome (свой профиль)
```bash
export PATH="$HOME/AppData/Local/hermes/hermes-agent/node_modules/.bin:$PATH"
agent-browser --headed --profile "$HOME/.agent-browser/profiles/xcom" open "https://x.com/login"
agent-browser snapshot -i      # ref-ы для кликов/ввода
agent-browser fill @e42 "login" && agent-browser click @e9
```

### B. Подключение к реальной пользовательской сессии (главный сценарий)
1. **Закрыть ВСЕ процессы Chrome** (иначе профиль заблокирован):
   ```bash
   powershell.exe -NoProfile -Command "Get-Process chrome -ErrorAction SilentlyContinue | Stop-Process -Force"
   ```
   Linux: `pkill -f chrome`
2. **Скопировать профиль целиком** (одних куки мало — сайт считает «новым устройством»):
   ```bash
   cp -r "/c/Users/tomas/AppData/Local/Google/Chrome/User Data/Default" "/c/Users/tomas/.agent-browser/profiles/chrome-x"
   ```
   Linux: `cp -r ~/.config/google-chrome/Default ~/.agent-browser/profiles/chrome-x`
3. **Запустить системный Chrome с debug-портом и скопированным профилем**:
   ```bash
   "/c/Program Files/Google/Chrome/Application/chrome.exe" \
     --remote-debugging-port=9222 --remote-allow-origins=* \
     --user-data-dir="C:\\Users\\tomas\\.agent-browser\\profiles\\chrome-x" \
     "https://x.com/home"
   ```
   **Linux (headless / без X-сервера):**
   ```bash
   google-chrome --headless --remote-debugging-port=9222 --remote-allow-origins=* \
     --user-data-dir="$HOME/.agent-browser/profiles/chrome-x" "https://x.com/home"
   ```
   или с Xvfb (нужен «видимый» браузер):
   ```bash
   xvfb-run -a google-chrome --remote-debugging-port=9222 --remote-allow-origins=* \
     --user-data-dir="$HOME/.agent-browser/profiles/chrome-x" "https://x.com/home"
   ```
4. Проверить порт: `curl -s http://127.0.0.1:9222/json/version`
5. Список вкладок: `curl -s http://127.0.0.1:9222/json` → найти вкладку по URL → взять `webSocketDebuggerUrl`
6. Выполнить JS: `python scripts/cdp_eval.py "x.com" "<expression>"` (см. scripts/cdp_eval.py)
7. agent-browser тоже умеет подключаться: `agent-browser --cdp 9222 get url` / `agent-browser --auto-connect get url`

## Питфоллы (все проверены на Windows + Chrome 151)

1. **Google-сессии не переносятся копией профиля** — Google детектит «новое устройство» и требует повторный вход (даже с полной копией профиля). Решение: один раз войти в headed/Xvfb Chrome, дальше куки живут для headless.
2. **OAuth / Google Sign-In не работает в headless** — кнопка «Continue with Google» открывает `window.open` попап, который в headless не срабатывает. CDP-клик не триггерит React `onClick`. Решение: подключиться к живой Chrome пользователя (`google-chrome --remote-debugging-port=9222` на его машине) — там уже есть активная Google-сессия, OAuth пройдёт без пароля.
3. **Демон agent-browser кэширует параметры запуска.** После первого запуска флаги `--profile/--headed/--executable-path` в новых командах игнорируются: `⚠ --profile, --headed ignored: daemon already running`. Фикс: `agent-browser close --all`, убить фоновые процессы, затем запуск с нужными флагами.
4. **Chrome отказывается открывать debug-порт на стандартной папке профиля**: `DevTools remote debugging requires a non-default data directory`. Фикс: копия профиля в другую папку (`~/.agent-browser/profiles/...`).
5. **Chrome 127+ требует `--remote-allow-origins`**: без него WebSocket → `403 Rejected an incoming WebSocket connection...`. Фикс: `--remote-allow-origins=*`.
6. **Куки в новых Chrome лежат в `<профиль>/Network/Cookies`** (SQLite), а не в `<профиль>/Cookies`. При частичном копировании бери Network/Cookies + Local Storage + Session Storage + Preferences.
7. **Google блокирует вход из automation-браузеров** («может быть небезопасно»). Решение: нативный логин сайте (email/пароль) или вход в обычном Chrome без automation-флагов.
8. **Копия куки ≠ живая сессия**: даже с `auth_token` сайт может показать форму входа. Тогда проси пользователя ввести логин/пароль в открытом окне. Если клавиатура не работает — схема B (обычный Chrome + CDP-порт).
9. **Windows-пути в agent-browser**: `--executable-path` принимает Windows-путь (`C:\\...`), MSYS-путь (`/c/...`) падает. Профиль — по имени (`Default`) или полным путём.
10. **Очистка куки через `chrome://settings/clearBrowserData`** — грубо, трогает чужой профиль; предпочитать копию профиля.

## Поиск в вебе, когда поисковики капчат curl
См. `references/curl-search-fallback.md` — какие движки работают (Brave HTML, GitHub API, HN Algolia), какие капчат (DDG, Bing, Yandex, searx, Reddit).

## Связанные файлы
- `scripts/cdp_eval.py` — выполнить JS на вкладке Chrome через CDP (ищет вкладку по подстроке URL)
- `references/curl-search-fallback.md` — обход блокировок поисковиков через curl/API

## Кредо
Сессия пользователя — его собственность: не чистить, не ломать, не логиниться «от его имени» без явной просьбы. Пароль пользователь вводит сам; я управляю навигацией и сбором данных.
