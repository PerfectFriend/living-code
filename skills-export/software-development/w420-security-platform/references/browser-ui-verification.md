# Browser UI verification for the W420 thin client (headless host, no DISPLAY)

Use when a change touches `app/dist/*.js` / `*.css` / `index.html` beyond syntax checks — especially overlay layers like `desktop.js` (window manager, taskbar, tray, fullscreen). Assert on computed styles and DOM state in a real browser, never claim from code reading.

## Serve the client
```python
# terminal tool ONLY, background=true — a foreground http.server is refused as a long-lived process
terminal(command="cd /home/thomas/TorquemadaAGI/app/dist && python3 -m http.server 8421", background=true)
```
- After an interrupted turn the background server may be dead: `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8421/index.html` → `000` means restart it (a «background process completed» notification from the harness also means the server exited — restart, don't assume).
- The harness browser caches JS aggressively: always reload with a bumped query — `goto_url('http://127.0.0.1:8421/index.html?v=3')` — otherwise you test the previous desktop.js.

## Drive and assert via browser_exec
- Call the page's public API inside `js()` and await it: `await window.Desktop.openWindow('net')`; assert on `getComputedStyle(el).display`, `classList`, `document.querySelectorAll('.w420-window').length`, `Desktop.state().activeApps`.
- Hotkeys: dispatch synthetic events — `document.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',altKey:true,bubbles:true,cancelable:true}))` — then wait ~400 ms before asserting (fullscreen path is async).
- Fullscreen assertions: on → `body.classList.contains('w420-full')`, в браузере `document.fullscreenElement` (в headless requestFullscreen может молча отказать без user gesture — тогда валидна только class-проверка); taskbar и TOOLS при fullscreen остаются видимыми (`getComputedStyle(#w420-taskbar).display=='flex'`), окна-инструменты НЕ растягиваются (их inline width не становится `100vw`); off → класс снят, `document.fullscreenElement==null`.
- Catch load-time script deaths: install `window.addEventListener('error', e => window.__errs.push(e.message+'@'+e.lineno))`, then `location.reload()`, then read `window.__errs` — a dead script often shows as `window.Desktop === undefined` with zero console output.
- Pitfall: comparing emoji button text inside `js()` fails on encoding — select tray/taskbar buttons by position (`btns.slice(-3)`), never by `textContent === '🧠'`.
- A section wrapped into a window changes its parent but stays in DOM — check `#v-term` exists, not that it is a direct child of `main`.

## Theme/skin verification (8 тем, этапы 40–41)
- Переключение через UI, не напрямую в DOM: `document.querySelector('#s-theme').value='amber'; document.querySelector('#s-theme').dispatchEvent(new Event('change'))` — ассертить `document.documentElement.dataset.theme=='amber'` и что `getComputedStyle(document.documentElement).getPropertyValue('--live').trim()` стала ожидаемым цветом темы.
- Прогнать все восемь тем (matrix, amber, cyan, violet, red, light, cyberpunk, vangogh): у каждой `--live` отличается, у открытого окна меняется computed `border-color` — это доказывает, что окна перекрашиваются мгновенно без reload.
- Persistence: `goto_url('…index.html?v=N+1')` (cache-bust), ассертить `data-theme` восстановился из localStorage и select `#s-theme` показывает сохранённое значение.
- Fullscreen + тема вместе: Alt+Enter on → `body.classList.contains('w420-full')`, taskbar виден; off → класс снят; при этом тема окна не сбрасывается. В НАТИВНОМ приложении fullscreen/decorations проверяются только вживую (окно ОС без рамок/заголовка) — в браузере нативный путь недоступен, он идёт через Rust-команду `app_fullscreen_toggle`.

## Desktop-evolution asserts (snap / task view / workspaces — фазы A–B)
- Pitfall: синтетический `dispatchEvent(new MouseEvent('mouseenter'))` в harness-браузере НЕ надёжно вызывает `onmouseenter`-обработчики — hover-логику (превью окна на taskbar) проверяй прямым вызовом экспортированного API: `await window.Desktop.showPreview('net', btn)` и ассертом геометрии превью; настоящая мышь firing native.
- Snap: `await window.Desktop.snapFocused('left')` при viewport 1920 → у wrap фокусного окна `style.left=='0px'`, `style.width=='960px'`; drag-путь: превью `.w420-snap-preview` виден, пока окно в пределах 14px от края.
- Task view: `Desktop.openTaskView()` → `#w420-taskview` виден, карточек == `Desktop.visibleApps().length`; полоса столов сверху: кнопок == число столов + 1 («+ новый»).
- Workspaces: `Desktop.newWs()` → `Desktop.state().ws.length==2` и `Desktop.visibleApps().length==0` на новом столе, wrapы чужого стола `display=='none'`; `Desktop.moveWindowToWs('net',1)` → `Desktop.win().net.ws==1`; `Desktop.switchWs(0)` → net скрыт, счётчик в taskbar упал; `Desktop.closeWs()` → окно вернулось на предыдущий стол (`win().net.ws==0`). Пейджер `#w420-ws-pager button` растёт 2→3 при новом столе.
- Layout persistence: после перемещений `JSON.parse(localStorage.getItem('w420-layout'))` содержит `win[id].ws`, `wsCount`, `wsIndex`; после cache-busted reload `Desktop.state().ws.length` восстановился.

## Full regression sweep (after any multi-phase desktop/UI change)
One `browser_exec` pass, assert everything, collect `window` errors for the whole run (`window.addEventListener('error', …)` before anything else — zero errors is the gate):
1. Apps: `for (const id of Object.keys(Desktop.apps())) await Desktop.openWindow(id)` — SKIP `aliasOf` apps (no `.element`, `parentElement` access throws); assert each non-alias app reaches `state=='open'` and its wrap `display=='flex'`; then close all, assert `activeApps.length==0`.
2. Themes: loop over all 8 theme ids, set via `#s-theme` value + `change` event, assert `document.documentElement.dataset.theme==id` and `getComputedStyle(document.documentElement).getPropertyValue('--live').trim()` equals the theme's expected color (each theme has a distinct `--live`).
3. Languages: `#s-lang` ru→en→es→ru with `change` events + ~400 ms waits; assert a known label flips (e.g. settings panel «Настройки»→«Settings»→«Ajustes») AND select option texts flip when their keys exist in the dicts (theme option labels are the classic miss — check `[...document.querySelector('#s-theme').options].map(o=>o.textContent)`).
4. Hotkeys (synthetic `KeyboardEvent` on `document`): Win+D toggles `Desktop.state().showDesktop`; Win+K opens `#w420-launcher`; Win+Tab opens `#w420-taskview`; Alt+Tab keydown opens `#w420-altsw` and **`keyup` with `key:'Alt'` closes it** (dispatching keyup with `key:'Tab'` does NOT close — test artifact, not a bug); Win+ArrowLeft snaps focused window to `left:0, width:50vw`; Win+Ctrl+D adds a workspace, Win+Ctrl+ArrowLeft/Right moves `wsIndex`.
5. Desktop context menu: dispatch `contextmenu` on `document.body` (NOT via `elementFromPoint` — it may land on an open window and the desktop menu won't open); assert the LAST visible `.w420-tray-menu` (`style.display!=='none'` — old menus stay in DOM hidden) contains the expected items; submenus (wallpapers/themes) open from its buttons.
6. drop: `new DataTransfer()` + `new File(...)` + `DragEvent('dragover'/'drop')` on a `.w420-dicon` → assert highlight class during dragover and a notification with the file name.

## Cleanup
- Kill the server with `pkill -f 'http.server 8421'` as a SEPARATE short command — inside a compound `&&`-chain it triggers the user-approval block and the whole chain times out without running.
