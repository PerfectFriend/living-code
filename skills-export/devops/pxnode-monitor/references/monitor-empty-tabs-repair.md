# Монитор PXNode: чинить пустые вкладки после падения render

## Симптом
Все вкладки монитора (60 сек, System/Services/Network/Chat/ParanoidX/Tests/Audit) пустые. Лог без ошибок, poll проходит, цикл отрабатывает (`cycle done in X.XXs`), TG алерты идут. Renер не молчит — просто ничего не появляется.

## Корневая причина
Цепочка рендеров в `_refresh_ui`: если одна функция падает без `try/except` — все последующие вкладки не вызываются вообще. Ошибка закапывается в traceback, нигде не логируется, потому что _refresh_ui зовётся через `GLib.idle_add` — исключение теряется. Особенно хрупко после того как много функций внесено (куча потенциальных точек отказа: лишний атрибут не в __init__, пустой dict из fetch_json).

## Диагностика
1. `systemctl is-active` + `pgrep -f node-monitor.py` — жив ли
2. `tail ~/.local/share/ParanoidX/node-monitor.log` — если есть `cycle done` но НИ ОДНОЙ строки `rendered <name>` — _refresh_ui не вызывается или вызывается молча.
3. Проверить, что вызов `GLib.idle_add(self._refresh_ui)` в конце `_poll` не был случайно снесён в блок if/except.

## Чиним (эталонный фикс 2026-08-25)
Каждую render-функцию в изолированном try/except + лог `rendered name`. Иначе одна гнилая функция убивает всю страницу.

Пример:
```python
def _refresh_ui(self):
    if self._stop: return False
    for name in ("_render_tab_system", ...):
        try: getattr(self, name)()
        except Exception as e: log(f"{name} error: {e}")
        else: log(f"rendered {name}")   # ← ОБЯЗАТЕЛЬНО логировать успех тоже, видно когда код дошёл
    self._safe_render_logs()
```

## Где ещё проявлялся этот класс бага в этой кодовой базе
- _tor_check_and_heal вставили в середину _poll и снесло блок auto-heal ещё ноды — проводим проверку последовательности defнов методов.
- dict `_latency_history`, `self.vpnchain`, `self._last_exit_ip` в __init__ уже были. Без них — AttributeError при первом UI render — вся вкладка падает.

## Правило на будущее
Monolith быстро ломается от множественных edits патчами. Для правок монитора > 50 строк — только write_file одним скриптом с `ast.parse` проверкой. Не серия patch.

## Кейс 2026-08-25 (вечер): «пусто кроме логов» — вызовы уехали ВНУТРЬ мёртвой зоны метода
Симптом тот же, но причина другая: при вставке tor-heal блока в `_poll` строки
`self._poll_tail_disk_mem_docker(data)` и `GLib.idle_add(self._refresh_ui)` оказались
ВНУТРИ тела самого `_poll_tail_disk_mem_docker` (после его `return False`).
Итог: `_poll` заканчивался на tor-check, `_refresh_ui` никогда не вызывался,
а «cycle done» продолжал писаться (poller-цикл жив) — идеальная маскировка.

Диагностика, которая сработала:
1. `py-spy dump --pid <PID>` (нужен sudo) — показывает реальные номера строк выполняемого файла.
   Сверить `<module> (node-monitor.py:N)` с `wc -l` файла: если совпадают — файл тот.
2. `awk 'NR>=A && NR<=B' file | grep -nE "^        (return|raise)"` — искать return уровня метода
   между началом `_poll` и строкой, которая «должна» выполняться. Найденный `return False`
   оказался хвостом `_tor_check_and_heal`, а вызовы UI — за ним в следующем методе.
3. Debug-лог первой строкой подозрительного метода (`log("DEBUG: _poll entered")`) +
   рестарт + grep лога — быстрый способ доказать, что процесс исполняет актуальный файл.
4. Ловушка pyc: `/home/thomas/bin/__pycache__/node-monitor.cpython-*.pyc` может быть протухшим;
   проверить заголовок (mtime/size) или просто удалить перед рестартом.

Фикс: перенести tail-вызовы (`_poll_tail_disk_mem_docker` + `GLib.idle_add(self._refresh_ui)`)
в конец `_poll`, рекурсивный вызов из мёртвой зоны удалить. После рестарта в логе должны
появиться `rendered _render_tab_*` на ВСЕ вкладки — это критерий успеха.

Мета-урок: py-spy + сверка номеров строк — единственный надёжный способ ответить
«какой код реально исполняется», когда всё остальное выглядит правильно.
