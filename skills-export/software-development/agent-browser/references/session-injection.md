# Внедрение сессии и работа с сохранёнными учётками

Задача: попасть в сайт, где у пользователя уже есть залогиненный браузер, — на машине без дисплея и без возможности ввести пароль.

## Порядок действий

1. **Найти живую сессию, а не просто куки.** В Chrome-профилях сессионные куки называются SID/SSID/APISID/`__Secure-3PSID`; их наличие означает лишь «когда-то входили». Проверка: открыть auth-origin (`https://accounts.google.com/`, `https://claude.ai/`, …) — если редирект на форму входа, сессии нет.
2. **Запустить браузер на нужном профиле.** `agent-browser close --all` (демон кеширует флаги) → `agent-browser --profile <полный путь> open <url>`. Профиль берётся из `agent-browser profiles` или из пути к user-data-dir; в Linux-профиле Chrome это `~/.config/google-chrome` и `~/.config/google-chrome-for-testing`, в Firefox — `~/.mozilla/firefox/<профиль>`.
3. **Проверить состояние страницы.** `agent-browser get url`, `get title`, `snapshot -i`. Признак залогиненности — отсутствие кнопки «Войти»/«Sign in» и наличие аватара; cookie-баннер закрыть кликом по ref.
4. **Если сессии нет — внедрить экспорт.** Пользователь выгружает куки из своего залогиненного браузера (JSON или cURL) и отдаёт файлом; дальше:
   ```bash
   agent-browser --profile <профиль> cookies set --curl <cookies.json> --domain <host>
   ```
   после чего повторить шаг 3.
5. **Секрет вводит только сейф, не агент.** Для учёток, сохранённых в credential vault: `browser_vault action=list` → handle вида `browser:<origin>\x1f<username>` (разделитель U+001F) → `action=fill` на открытой странице того же origin. Если vault не может определить origin текущей страницы — он не видит эту вкладку: открой её в том же браузере, где работает vault, и повтори.

## Ошибки, которые выглядят как «сломанный инструмент», но это не так

| Симптом | Причина | Что делать |
|---|---|---|
| `--profile`/`--headed` проигнорированы | демон уже работает с другими флагами | `agent-browser close --all`, потом запуск |
| «Missing X server or $DISPLAY» | `--headed` без дисплея | работать headless; сессию внедрять куками |
| «no vault item with handle …» | handle скопирован с табом вместо `\x1f` | взять handle из `action=list` как есть |
| «Could not determine the current page origin» | vault не видит вкладку (другая сессия/bridge) | открыть страницу в браузере vault |
| страница показывает «Sign in», хотя куки есть | сессия истекла | проверить auth-origin и внедрить экспорт |

## Файлы

- `agent-browser upload <sel> <files...>` — приложить файл к `input[type=file]` (архив, скриншот, лог).
- CDP-альтернатива для вложений: `DOM.querySelector` → `DOM.setFileInputFiles` с путём к файлу (используется в `LivingCode/orchestration/scripts/cloud_audit.py`).
