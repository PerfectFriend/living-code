---
name: plasma-repair-runbook
description: "Health-check and repair runbook, specific to this machine."
---

# plasma-repair: runbook для этой машины

## Когда

Пользователь пишет «plasma broken again, fix it please». На этой машине это
уже закрытая проблема: guard стоит и работает. Задача — сначала проверить,
что защита не отвалилась, а не лечить с нуля.

## Пять секунд до ответа

```bash
export XDG_RUNTIME_DIR=/run/user/$(id -u)
export DBUS_SESSION_BUS_ADDRESS=unix:path=$XDG_RUNTIME_DIR/bus

~/.local/bin/plasma-fc-guard --status
# Здорово:  OK: fontconfig-кэш цел (cache-9), plasmashell active
# Битый:    BROKEN: симлинк <хеш>-le64.cache-9 -> <тот же хеш>.cache-12

# Если битый: guard сам пересоберёт, закроет, оживит plasmashell
~/.local/bin/plasma-fc-guard

# Что реально происходило за последние несколько часов
tail -25 ~/.cache/plasma-fc-guard.log
```

## Что уже на месте — не трогать

| Предмет | Роль |
|---|---|
| `~/.local/bin/plasma-fc-guard` | guard: byte-check (`0x09@4`), rebuild, re-lock `chmod 555`, revive plasma |
| `~/.config/systemd/user/plasma-fc-guard.{service,timer}` | `OnBootSec=2min`, `OnUnitActiveSec=2min`, enabled |
| `~/.cache/fontconfig` | должен быть `dr-xr-xr-x` (555) — это сама защита |
| `~/.cache/plasma-fc-guard.log` | журнал действий |

## Битый vs здоровый

| Проверка | Битый | Здоровый |
|---|---|---|
| `fc-match sans` | `KaTeX_AMS-Regular.woff` | `NotoSans-Regular.ttf` |
| байт@offset 4 в cache-9: `od -An -tu1 -j4 -N1` | `0x0c` | `0x09` |
| симлинков `cache-9 → cache-12` | > 0 | 0 |
| режим каталога | `755` | `555` |
| stack plasmashell из journal | `FcCharSetHasChar` → `QTextEngine::shapeText` | — |

## Кто пишет в домашний кэш — доказанные факты

| Писатель | Формат | Попадает в `~/.cache/fontconfig`? |
|---|---|---|
| системная fontconfig 1.16.1 (Ubuntu) | 9 | да, корректно |
| flatpak runtime 25.08 (Chrome, Chromium) | 12 | **нет** — пишет в `~/.var/<id>/cache` |
| flatpak runtime 26.08 (Obsidian) | 11 | **нет** по той же схеме |
| native Chrome | система (9) | да, норма |

**Flatpak Chrome отвергнут проводные доказательства.** `filesystems=host-etc`
не даёт Flatpak-сборке попасть в `~/.cache/fontconfig`, несмотря на timestamp
02:36 и битый кэш-12 рядом с её запуском. Причина — **обновление системного
fontconfig 26.09 в 01:22** записал домашний кэш уже в формате 12.

## Три ловушки из сегодняшнего

1. **Purge-only не работает.** Очистка без `chmod 555` возвращается через
   2 минуты. Правильный первый ход: rebuild + lock + `plasma-fc-guard` с той же
   секунды.

2. **Свои диагностические скрипты ломали кэш.** Семь shell-файлов в
   `~/.hermes/cache/scratch/`, которые делали `chmod 755; rm -rf; mkdir` по
   живому каталогу, обезврежены (`chmod -x`). Их действия зафиксированы в
   `plasma-fc-guard.log` как ремонты в 12:45/12:51/12:55. Любая
   дальнейшая диагностика — против отдельного `XDG_CACHE_HOME`, не живой.

3. **`drkonqi` фиксирует старые coredump задним числом.** Много crash-линий
   после ремонта не означает рецидив. Окно считать от
   `ActiveEnterTimestamp`, а не от `-5min`.
