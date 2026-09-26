# Tor auto-heal в node-monitor.py — встроено 25.08.2026

Блок C4 в `_poll` (метод `_tor_check_and_heal`) — автоматическое лечение tor
без участия человека. Вызывается каждый цикл опроса.

## Проверка здоровья (каждый цикл)
1. Последний `Bootstrapped N%` из всего tor-server.log
2. Control Port: `GETINFO status/circuit-established` (SAFECOOKIE auth, порядок байт
   cookie+client+server — см. tor-obfs4-vpn-chain.md)
3. Healthy = bootstrap 100% И circuit-established=1. Оба условия, иначе ложное здоровье.

## Лестница лечения
| Попытка | Действие |
|---|---|
| 1-й провал | `systemctl --user restart paranoidx-tor-server.service` |
| 2-й+ | свежая пачка obfs4-мостов с BridgeDB (`/moat/circumvention/builtin`), перезапись Bridge-строк в torrc, рестарт |
| BridgeDB недоступен | plain restart |

## Защита от рестарт-лупов (требование владельца)
- Кулдаун 600 с между лечебными действиями (`_tor_last_action_ts`)
- TG-алерт не чаще раза в 1800 с (`_tor_last_alert_ts`)
- «✅ tor recovered» только на переходе unhealthy→healthy

## Методы
- `_tor_bootstrap_pct()` — последний % из лога
- `_tor_circuits_ok()` — control-port проверка цепей
- `_fetch_obfs4_bridges()` — POST https://bridges.torproject.org/moat/circumvention/builtin,
  парс `data["obfs4"]`, строки `Bridge obfs4 ...`
- `_rewrite_bridges(lines)` — заменяет старые `Bridge *`-строки в torrc-server
- `_tor_check_and_heal(data)` — оркестрация, вызывается из `_poll` после блока C3

## Критический питфолл при вставке в _poll
Вставка нового блока В СЕРЕДИНУ функции _poll отсекает хвост (disk/memory/docker
проверки) — он становится unreachable после `return`. Лечение: вынести хвост в
отдельный метод `_poll_tail_disk_mem_docker(data)` и вызвать его из конца `_poll`
перед `GLib.idle_add(self._refresh_ui)`. Так и сделано.

## Изоляция рендеров вкладок (второй краш того же дня)
Цепочка рендеров в `_refresh_ui` без try/except: одно исключение обрывает все
последующие вкладки → «все вкладки пустые». Теперь:
```python
for name in ("_render_tab_system", "_render_tab_services", "_render_tab_network",
             "_render_tab_chat", "_render_tab_paranoidx",
             "_render_tab_tests", "_render_tab_audit"):
    try:
        getattr(self, name)()
    except Exception as e:
        log(f"{name} error: {e}")
```
Ошибки видны точечно в node-monitor.log, остальные вкладки продолжают рисоваться.
