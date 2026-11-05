# state.db maintenance (Hermes)

Где живёт вес (проверено на state.db ~2.4 ГБ): `messages`, `state_meta` (кеш `gateway.admission.result.v1.*` — сотни МБ по ~1 МБ на запись), FTS-индексы `messages_fts*`; свободное место внутри файла = `PRAGMA freelist_count` × `page_size`.

sqlite3 в этой системе: `~/build/android-sdk/platform-tools/sqlite3`.

## Диагностика (read-only, безопасно при живом gateway)

```bash
S=~/build/android-sdk/platform-tools/sqlite3
$S ~/.hermes/state.db "PRAGMA page_size; PRAGMA page_count; PRAGMA freelist_count;"
$S ~/.hermes/state.db "SELECT name, SUM(pgsize)/1048576.0 AS mb FROM dbstat GROUP BY name ORDER BY mb DESC LIMIT 10;"
$S ~/.hermes/state.db "SELECT COUNT(*), SUM(length(value))/1048576.0 FROM state_meta WHERE key LIKE 'gateway.admission.result.%';"
```

## Чистка state_meta (можно при живом gateway — WAL)

Только завершённые результаты (`completed=1`) — они терминальные:

```bash
$S ~/.hermes/state.db "PRAGMA busy_timeout=8000; DELETE FROM state_meta WHERE key LIKE 'gateway.admission.result.%' AND json_extract(value,'$.result.completed')=1; SELECT changes();"
```

## VACUUM — только в окне с остановленным gateway

- VACUUM возвращает freelist файлу и требует отсутствия writer'ов → стоп `gateway run` + `cron.scheduler`.
- Команды stop/restart gateway из терминала внутри gateway **заблокированы сканером** — выполнять в отдельном shell владельца (выдавать ему блок команд).
- `hermes sessions optimize-storage --yes` делает ТОЛЬКО rebuild FTS-индекса и при уже-актуальном layout v23 говорит «нечего сжимать» — VACUUM и чистку state_meta он не выполняет.

```bash
# бэкап перед VACUUM (WAL-aware, можно при живом gateway)
$S ~/.hermes/state.db ".backup '/home/thomas/state.db.pre-compact.db'"
# окно простоя (в отдельном shell!)
pkill -f "gateway run"; pkill -f "cron.scheduler"; sleep 3
$S ~/.hermes/state.db "PRAGMA wal_checkpoint(TRUNCATE); VACUUM;"
du -h ~/.hermes/state.db*
nohup hermes gateway start >/dev/null 2>&1 &   # cron.scheduler поднимается вместе с gateway
```

После — проверить: `pgrep -af "gateway run|cron.scheduler"`, `hermes cron list` (джобы на месте).
