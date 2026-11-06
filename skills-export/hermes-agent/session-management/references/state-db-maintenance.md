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

## Массовое удаление старых сессий (онлайн, при живом gateway)

- `hermes sessions prune --older-than 7d` выбирает ТОЛЬКО завершённые (ended) сессии: archived и pinned исключены по умолчанию, а старые oneshot/cron-сессии без `end_reason` prune вообще недосягаемы. Для них — цикл `hermes sessions delete --yes <id>`.
- ID брать read-only запросом (pinned=0 в COALESCE, чтобы NULL не считался запиненным к удалению):

```bash
$S "file:$DB?mode=ro" "SELECT id FROM sessions WHERE started_at < strftime('%s','now')-7*86400 AND COALESCE(pinned,0)=0;"
```

- Рабочий рецепт (параллельно, с логом и подсчётом фейлов):

```bash
$S "file:$DB?mode=ro" "SELECT id FROM sessions WHERE started_at < strftime('%s','now')-7*86400 AND COALESCE(pinned,0)=0;" > ids.txt
xargs -P 4 -I{} sh -c 'hermes sessions delete --yes "$1" >>del.log 2>&1 || echo "FAIL $1" >>del.log' _ {} del.log < ids.txt
# verify: COUNT(*) WHERE started_at < cutoff должен стать 0; pinned-сессии на месте
```

- Pitfall: в `sh -c 'script' _ {}` входной item — это `$1`; без placeholder `_` он уходит в `$0`, и команда молча выполняется с пустым id («No session ''»). Всегда давать xargs stdin редиректом `< ids.txt` — без него xargs читает пустой ввод и завершается rc=0, вообще ничего не удалив.
- `PRAGMA wal_checkpoint(TRUNCATE)` и чистка state_meta (выше) — онлайн-безопасны в WAL с `PRAGMA busy_timeout`; VACUUM — только в окне остановленного gateway (ниже). Файл после удаления строк не уменьшается сам — место уходит во freelist и переиспользуется новыми записями.