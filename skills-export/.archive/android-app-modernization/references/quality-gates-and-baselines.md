# Гейт, baseline и разбор артефактов

Конкретные команды для проекта на Kotlin/Android с detekt + ktlint + JVM-тестами + golden-скриншотами. Подставь реальные имена задач своего проекта, но сохраняй структуру: **сборка → линтеры → тесты → скриншоты**, всё одной командой.

## Единый гейт

```bash
cd /path/to/project
timeout 560 ./gradlew assembleDebug detekt ktlintCheck testDebugUnitTest verifyRoborazziDebug --console=plain > /tmp/gate.log 2>&1
echo "GATE_EXIT=$?"
grep -E "^BUILD|FAILED" /tmp/gate.log | head -3
```

- `--console=plain` — иначе вывод нечитаем в логе.
- Линтеры при необходимости форсировать: `detekt --rerun-tasks` / `ktlintCheck --rerun-tasks`, иначе задачи уйдут в `UP-TO-DATE` и ничего не проверят.
- **Всегда печатай код возврата.** «BUILD SUCCESSFUL» в середине лога ничего не значит, если процесс обрвался на таймауте или был убит перезапуском сессии.
- Длинный гейт — `terminal(background=true, notify_on_complete=true)`, но exit-код всё равно проверяй в логе после завершения.

## Разбор detekt: SARIF, а не только exit-код

Отчёт лежит в `app/build/reports/detekt/detekt.sarif`. Найти нарушения, не попавшие в baseline:

```bash
python3 - <<'PY'
import json, pathlib
sarif = json.loads(pathlib.Path("app/build/reports/detekt/detekt.sarif").read_text())
for run in sarif.get("runs", []):
    for r in run.get("results", []):
        loc = (r.get("locations") or [{}])[0].get("physicalLocation", {})
        path = (loc.get("artifactLocation") or {}).get("uri", "?")
        print(r.get("ruleId"), path, (loc.get("region") or {}).get("startLine"))
PY
```

Нулевой список = новых нарушений нет (при условии, что baseline отфильтрован самим detekt'ом).

### Отчёт на диске может быть устаревшим и вводить в заблуждение

Файлы в `app/build/reports/detekt/` (`.md`, `.xml`, `.sarif`, `.html`) перезаписываются только при реальном запуске задачи. Если последний прогон падал или линтер был `UP-TO-DATE`, на диске лежит отчёт ПРЕДЫДУЩЕГО успешного прогона — с `Findings (0)` и «0 code smells», хотя сборка падала с «Analysis failed with 1 weighted issues».

Проверяй свежесть перед чтением выводов:

```bash
stat -c '%y %n' app/build/reports/detekt/*
grep -n "Findings" app/build/reports/detekt/detekt.md
```

Расхождение mtime отчёта со временем падения = отчёт не describes этот прогон. Форсируй свежий анализ и жди его завершения:

```bash
./gradlew :app:detekt --rerun-tasks --console=plain > /tmp/detekt.log 2>&1
echo "EXIT=$?"; grep -E "^BUILD|weighted issues" /tmp/detekt.log
```

Сообщение «N weighted issues» не содержит имени правила — имя и файл достаются из SARIF/XML уже свежего отчёта.

### Локальная копия CI-проверки метрик

Если CI сравнивает закоммиченный снапшот с пересчитанным (игнорируя строку `Generated:`), повтори эту проверку локально до пуша — иначе узнаешь о расхождении из красного CI:

```bash
python3 tools/metrics.py --markdown build/metrics.md --json build/metrics.json --quiet
diff -u <(grep -v '^Generated:' docs/METRICS.md) <(grep -v '^Generated:' build/metrics.md) && echo METRICS_OK
```

Если дифф непустой — пересчитай снапшот тем же скриптом (`--markdown docs/METRICS.md`) и закоммить результат вместе с кодом.

## Baseline: только сжатие, с доказательством

Расположение baseline задаётся в `app/build.gradle.kts` (блок `detekt { baseline = ... }`) — проверь, какой файл используется, прежде чем править.

```bash
cp config/detekt/detekt-baseline.xml /tmp/baseline_before.xml
./gradlew detektBaseline --console=plain
python3 scripts/baseline_diff.py /tmp/baseline_before.xml config/detekt/detekt-baseline.xml
```

- `./gradlew detekt --generate-baseline` — **не работает**: CLI-флаг игнорируется плагином, команда завершается с кодом 0 и файл не меняется. Используй проектную задачу `detektBaseline`.
- Структура baseline: ID лежат как отдельные элементы `<ID>` — извлекай их через `root.iter('ID')`, а не через `error/@source` (такой разбор даёт пустой результат и выглядит как «ничего не изменилось»).
- `scripts/baseline_diff.py` печатает removed/added по правилам и возвращает ненулевой код, если появились новые нарушения — это и есть проверка инварианта «baseline только сжимается».

## Разбор JUnit XML: реальное число тестов

```bash
python3 - <<'PY'
import glob, xml.etree.ElementTree as ET
tests = failures = errors = 0
for f in glob.glob("app/build/test-results/testDebugUnitTest/*.xml"):
    r = ET.parse(f).getroot()
    tests += int(r.get("tests", 0)); failures += int(r.get("failures", 0)); errors += int(r.get("errors", 0))
print(f"tests {tests} failures {failures} errors {errors}")
PY
```

## Сортировка импортов под ktlint

Layout: `*,java.**,javax.**,kotlin.**,^`, алиасы (`as`) последней группой. Внутри группы сравнение — case-sensitive ASCII по пути **без префикса `import `**.

Два правила, которые ломают гейт чаще прочих:

- **Пустых строк между импортами быть не должно.** `ImportOrdering` требует непрерывный блок; пустая строка между группами — нарушение, даже если порядок верный.
- **ID baseline-записи включает весь список импортов файла.** Добавление одного импорта инвалидирует запись, и правило начинает срабатывать снова. Чинится нормализацией блока, а не новой записью в baseline.

Нормализуй скриптом `scripts/normalize_imports.py <files...>` — он сортирует блок, убирает пустые строки внутри него, оставляет ровно одну пустую строку после `package` и проверяет дубли:

```python
import pathlib, re
def group(path):
    if re.search(r"\bas\s", path): return 4          # алиасы — последние
    if path.startswith("java."): return 1
    if path.startswith("javax."): return 2
    if path.startswith("kotlin."): return 3
    return 0                                        # всё остальное — первой
```

## Baseline по тексту объявления: почему правило «срабатывает снова»

У style-правил (`UndocumentedPublicProperty`, `ImportOrdering`, `MaxLineLength`) ID в baseline включает исходный текст декларации или весь блок импортов. Поэтому замена литерала внутри объявления — даже когда имя свойства не менялось — инвалидирует baseline-запись, и detekt начинает видеть то же нарушение заново.

Порядок действий:

1. Найти нарушение в SARIF и открыть строку объявления.
2. Сравнить её с версией из `git show HEAD:<file>`: если текст объявления изменился — это оно.
3. Починить **без роста baseline**: добавить KDoc (снимает `UndocumentedPublicProperty`), разбить длинную строку, вынести литерал в константу, убрать пустые строки в импортах. Перед вставленным KDoc нужна пустая строка, иначе прилетит `SpacingBetweenDeclarationsWithComments`.
4. Только после этого перегенерировать baseline и снова прогнать `scripts/baseline_diff.py` — новых записей быть не должно.

## Длинные и непрозрачные литералы

Значения, похожие на случайные (ключи, onion-адреса, URI с паролем), опасны в двух местах:

- **Вывод инструментов усекает или маскирует длинные значения** — перепечатанная из вывода строка может оказаться короче оригинала: правка пройдёт, а данные испорчены.
- **В исходнике бывают невидимые символы** (U+00A0) внутри литерала — exact-match по набранной строке не находит ничего.

Рабочий способ:

```bash
python3 scripts/inspect_literals.py <file> <marker>   # repr + sha256-префикс + флаг не-ASCII
```

Извлекай значение программно из исходника, вставляй его в правку и сверяй sha256-префикс до и после — значение не должно измениться. Ищи по коротким уникальным маркерам, а не по длинному литералу, и всегда проверяй ожидаемое число совпадений: при несовпадении сначала подозревай набранную иглу, а не файл.

## JVM против Robolectric

- Доменный код не должен тянуть `android.*` — иначе тесты требуют Robolectric и замедляются в разы.
- Логгер в домене — интерфейс-порт с noop-реализацией; Android-адаптер живёт вне домена.
- ViewModel с тяжёлым конструктором (БД, VPN, звук, сетевые запросы в `init`) не конструируется в hermetic-тесте: выноси зависимости за конструктор или инжектируй порты.

## CI

- Workflow запускает **тот же гейт**, что и локально, иначе CI ловит не то, что проверяешь ты.
- Метрики (`docs/METRICS.md`) пересчитываются скриптом в репозитории; CI проверяет их свежесть — иначе метрики молча расходятся с кодом.
- Надёжный способ починить CI, где пакеты SDK ставятся одной командой: перечислить пакеты явным списком (`platform-tools`, `platforms;android-35`, `build-tools;35.0.0`), иначе установка молча ничего не ставит и первый же шаг падает без внятной причины.
