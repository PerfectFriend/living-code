# Protocol gates — инвентарь и когда что запускать

Детерминированные гейты слоя протокола Живого Кода (все с exit-code семантикой: 0 = зелёно, иначе блок).
Базовые пути: `orchestration/scripts/`, `orchestration/tests/`.

## Инвентарь

| Скрипт | Назначение | Когда запускать |
|---|---|---|
| `tests/protocol_benchmark.py [--quick]` | held-out benchmark протокола (LC-EVAL): бан в активных полях маршрутизации, PROTOCOL_MODEL, py_compile всех scripts, bash -n обёрток, валидность обоих jobs.json, check_roster rc=0, null/liar-тесты, release_gate, свежесть snapshot, guard selftest, KG-схема, наличие ключевых ролей в ростере | После ЛЮБОЙ правки протокола — обязан быть зелёным целиком |
| `scripts/release_gate.py` | L2-гейт приёмки: py_compile + bash -n + check_roster + guard selftest + kg_validate + journal_lint (INFO) + condition_snapshot (WARN) | Перед релизом/приёмкой правки; уже в чек-листе `release_project.py` |
| `tests/test_admission_gate.py` | null/liar-тесты admission-гейта (liar с N=0 падает, null падает, честный проходит, baseline-регрессия падает, LOW_SAMPLE) | При любом изменении `evidence_gate.py` |
| `scripts/evidence_gate.py <report|-> [role] [--baseline X] [--min-sample N] [--min-grounded X]` | валидация отчёта роли: grounded numbers, hollow-паттерны, N=0 ⇒ NOT_VERIFIED, baseline-регрессия с причиной, `finished_claimed`/`accepted` | Перед принятием отчёта роли |
| `scripts/check_roster.py [--update]` | CI-гейт ростера; пустой ростер (N=0) = error | После любого изменения jobs.json; `--update` перегенерирует `roster.json` из живого реестра |
| `scripts/guard_action.py check\|approve\|selftest <class>` | human-гейт линии разлома: `push-protected`, `delete`, `model-change`, `ban-edit`, `cron-disable` | `check` перед таким действием; `approve` — ручное одобрение владельцем (TTL 1ч) |
| `scripts/git_push_guarded.sh <args git push>` | пуш репозитория протокола через гейт владельца | Вместо прямого `git push` в репо протокола |
| `scripts/condition_snapshot.py snapshot\|check\|show` | снимок условий (stale-score rule): модель, хеши engine/roster/jobs/configs/wrappers | `snapshot` после каждой принятой правки; `check` — в benchmark (fatal) и check_roster (warning `CONDITION_STALE`) |
| `scripts/journal_lint.py [--lines N] [--strict]` | провенанс журнала: утверждения о готовности обязаны нести `[VERIFIED <cmd>]` или `[REPORTED]` | После циклов ролей; в release_gate — INFO-режим |
| `scripts/role_pulse.py [--json]` | deadman-пульс ролей: ЖИВ / БОЛЕН / МЁРТВ по возрасту последнего запуска vs расписание; exit 1 при МЁРТВ | По расписанию (джоб LV-role-pulse) и вручную |
| `scripts/kg_migrate.py` / `scripts/kg_validate.py` | миграция (с бэкапом `.bak-<ts>`) и валидация knowledge-graph по схеме v3: 4 типа связей (semantic/temporal/causal/entity) + провенанс у каждого ребра/узла, статусы DRAFT/STUDIED/DEPLOYED/RETIRED + `retire_reason`; висячие ссылки получают stub-узлы | `migrate` — один раз на старый граф; `validate` — в release_gate и benchmark |

## Правила, которые стоят за гейтами

- **N=0 ⇒ не проверено.** Любой гейт со счётчиком проверенных артефактов обязан падать при нуле; «зелёный при 0 проверенных» — ложь гейта.
- **Бан-модель детектить только в активных полях маршрутизации** (`job.model`, ключи `model:` в YAML, аргументы движка/обёртки), а не сырым substring-grep по файлам: константа бана, блок HISTORICALLY_DEAD, комментарии в шапках обёрток и исторические `model_snapshot`/`last_error` легитимно содержат токен — иначе проверка ругается на само определение бана.
- **Снимок условий хеширует только стабильные поля.** Hermes перезаписывает таймстемпы (`next_run_at`, `last_dispatch`) в `~/.hermes/cron/jobs.json` при каждом `cron list`/`run` — сырой хеш файла протухал бы сам по себе; хешировать только семантические поля (id/name/model/provider/script/enabled/schedule).
- **Бенчмарк детерминирован:** волатильные входы (хвост живого журнала, пульс ролей) — только INFO-строки, никогда fail.
- **Fault-line:** human-одобрение только на необратимых/«наружу» действиях (push в protected, удаление, смена модели, правка бана, отключение крона); всё остальное — постфактум-аудит в журнал с before/after.
- **После изменения live-реестра кронов:** дописать джоб в зеркало `orchestration/jobs/jobs.json`, затем `check_roster.py --update`, гейт обязан быть rc=0.
- **Новый крон:** `hermes cron create "<cron-expr>" --name <N> --no-agent --script <path> --model <M> --provider nvidia --pin --workdir <dir> --deliver local "<промпт позиционным аргументом>"` — флага `--prompt` у команды нет.
- **Глобальный конфиг `~/.hermes/config.yaml` прямой записи агентом не поддаётся** (guard отказывает) — только `hermes config set <key> <value>`.
- **Проверка бана прогоном:** вызвать движок с ban-моделью — ожидается exit 3 без вызова API и маркер `[SECURITY_INCIDENT]` в журнале.
