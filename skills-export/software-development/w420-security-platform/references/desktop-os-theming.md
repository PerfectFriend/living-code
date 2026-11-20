# Desktop OS theming — как добавить скин со своими шрифтами и палитрой

Применяется к десктоп-слою W420 (`app/dist/desktop.js` + `w420-desktop.css` + инлайн-стили `index.html`).

## 1. Блок темы (обязательно в index.html, не в w420-desktop.css)

Темы — это наборы CSS-переменных в инлайн-`<style>` `app/dist/index.html`:

```css
:root[data-theme="vangogh"]{--live:#ffd75e;--sim:#ff8c42;--wip:#7ec8ff;--bg:#101a4d;--panel:#1b2760;--head:#24327a;--ink:#f5ecd4;--line:#4d5cab;--glow:rgba(255,215,94,.4);--fh:'Caveat',cursive;--fb:'Caveat','Segoe Script',cursive;color-scheme:dark}
```

Дефолты в `:root`: `--fh:Orbitron,sans-serif; --fb:'Share Tech Mono',ui-monospace,monospace`.

Фоновые украшения темы — отдельными правилами после блока, напр.:
`:root[data-theme="vangogh"] body{font-size:16px;background:radial-gradient(...),var(--bg)}`

## 2. Регистрация темы в UI (второе обязательное место)

`<option value="vangogh">Ван Гог (звёздная ночь)</option>` в селекте `#s-theme` (панель настроек, рядом с `#s-lang`). `applyTheme()` в `i18n.js` универсален — ничего менять не надо; сохранение идёт через `settings_get/set` → `~/.w420/settings.json`.

## 3. Шрифты темы — только локальные woff2 (приложение offline-first)

- Скачивать через css2 API с Chrome-UA, чтобы получить woff2:
  `curl -s -A 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36' 'https://fonts.googleapis.com/css2?family=Caveat:wght@500;700&display=swap'`
- Брать URL из блоков `/* latin */` И `/* cyrillic */` (RU-интерфейс без кириллицы — битый текст). Variable-шрифты могут отдавать один файл на оба веса — это нормально, объявлять оба `@font-face`.
- Файлы класть в `app/dist/fonts/<name>-<subset>-<weight>.woff2`, `@font-face` с `unicode-range` (скопировать из css2-ответа) — в `fonts/fonts.css`, с комментарием лицензии (Caveat/Orbitron — SIL OFL, см. THIRD_PARTY_NOTICES).
- Pitfall: шортхенд `font:13px/1.5 var(--fb)` с var() в Chromium даёт ПУСТОЙ computed font-family — только longhand: `font-family:var(--fb); font-size:13px; line-height:1.5`. То же для `.logo/h2/.v` с `var(--fh)`. Все inline `font-family:'Share Tech Mono',…` в `desktop.js` — на `var(--fb)`.

## 4. Никаких хардкод-цветов в десктоп-слое

- Фоны `#w420-taskbar`, `#w420-tray`, `.w420-tray-menu`, `#w420-tools-menu`, `.w420-notify`: не `rgba(4,18,4,.95)`, а `color-mix(in srgb, var(--head) 94%, transparent)`.
- Свечения: `box-shadow: 0 0 30px var(--glow)` вместо захардкоженного `rgba(0,255,65,…)`.
- Иначе смена темы не перекрашивает taskbar/трей/меню/окна.

## 5. Проверка темы в браузере (headless)

- Тестовый сервер: `python3 -m http.server 8421 --bind 127.0.0.1` из `app/dist` с `background=true`. Сервер МОЖЕТ умереть между сессиями — сначала `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8421/index.html`, при 000 — перезапустить.
- В browser_exec после падения вкладка может остаться на `about:blank` — всегда `goto_url('http://127.0.0.1:8421/index.html?v=N')` с cache-buster, а не `new_tab` (TargetAlreadyLoaded).
- Ассерты на тему: `getComputedStyle(document.documentElement).getPropertyValue('--live')` равна ожидаемому цвету; `getComputedStyle(document.body).fontFamily` НЕ пустая и содержит шрифт темы; у открытого окна computed `border-color` поменялся; после reload `data-theme` восстановлен из настроек.
- Не более ~5 с await внутри одного `js()` — IPC-таймаут 5 с; длинные ожидания (blur-таймер 5 с) — отдельными вызовами с `time.sleep` между ними.

## 6. Текущие темы

| тема | --live | шрифты |
|---|---|---|
| matrix / dark | #00ff41 | Orbitron + Share Tech Mono |
| amber | #ffb000 | как matrix |
| cyan | #00e5ff | как matrix |
| violet | #b26bff | как matrix |
| red | #ff2244 | как matrix |
| light | #0a7a2f | как matrix, color-scheme:light |
| cyberpunk | #ff2bd6 (sim #00f0ff) | Orbitron + Share Tech Mono, неоновые radial-gradient |
| vangogh | #ffd75e на синем #101a4d | Caveat (рукописный) как --fh/--fb, «звёздный» фон, окна 14px radius |
