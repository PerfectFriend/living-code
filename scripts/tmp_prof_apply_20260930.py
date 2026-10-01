#!/usr/bin/env python3
"""Проход 14: обновить граф знаний, WIKI и Учебник (read-modify-write с бэкапами)."""
import json
import os
import shutil
import time

STAMP = time.strftime("%Y%m%d-%H%M")
KB = "/home/thomas/LivingCode/knowledge-base"
GRAPH = f"{KB}/knowledge-graph.json"
WIKI = f"{KB}/WIKI.md"
TEXTBOOK = "/home/thomas/Documents/ObsidianVault/Учебник.md"

# ---------- 1. ГРАФ ----------
d = json.load(open(GRAPH, encoding="utf-8"))
shutil.copy2(GRAPH, f"{GRAPH}.bak-prof-{STAMP}")

NODES = [
    dict(id="kb:pass14-xscraper", label="x-scraper-no-api — сбор X через живую сессию браузера (Playwright, без API-ключа)",
         type="topic", priority=1, status="studied", studied="2026-09-30",
         file="knowledge-base/Pass14-X-Scraper-No-API-Session-Scraping-2026.md",
         props={"laya": 1.6583, "repo": "JoinArtisanVent/x-scraper-no-api", "github_api": "404 (не подтверждён)",
                "npm": "404", "license": "MIT (в файлах вендора)", "verdict": "не ставить: нет подтверждённой поставки; в cron невозможно (нужен ручной вход)"}),
    dict(id="kb:pass14-jeff", label="Jeff — крошечные калиброванные решатели (Qwen3.5-0.8B/2B, Gemma4) с /v1/systemone",
         type="topic", priority=1, status="studied", studied="2026-09-30",
         file="knowledge-base/Pass14-Jeff-Tiny-Calibrated-Decision-Models-2026.md",
         props={"laya": 1.5509, "repo": "firelex/jeff", "stars": 1176, "license": "MIT; веса Apache-2.0",
                "hf": "mstrasser/Jeff-Qwen3.5-0.8B (820 загрузок)", "latency": "22 мс GPU / 463 мс CPU 32 потока",
                "boundary": "классификация ~уровня Jev, рассуждение проваливается (BBH 64 против 94.3)"}),
    dict(id="kb:pass14-intentrouter", label="Intent-Router — типизированный IntentSpec как первый артефакт (427★, MIT)",
         type="topic", priority=2, status="studied", studied="2026-09-30",
         file="knowledge-base/Pass14-Intent-Router-IntentSpec-Compiler-2026.md",
         props={"laya": 1.4930, "repo": "angel291592/Intent-Router", "stars": 427,
                "claims": "bare N=5 vs skill N=3, ветка отказа кеша 3/3 против 0/5",
                "take": "форма вердикта {constraint, verdict, pointer} + правило одного вопроса"}),
    dict(id="kb:pass14-seiso", label="Seiso — линтер конвенции Markdown (Rust, 153★): 5 stable из 26 правил, языковые правила только EN/ZH/JA",
         type="topic", priority=2, status="studied", studied="2026-09-30",
         file="knowledge-base/Pass14-Seiso-Markdown-Convention-Linter-2026.md",
         props={"laya": 1.4491, "repo": "scarletkc/seiso", "stars": 153, "license": "MIT",
                "registries": "crates.io 0.3.0 (47 загрузок), PyPI 0.3.0, npm @scarletkc/seiso 0.3.0",
                "live": "uv tool run --from seiso seiso 0.3.0; на русском тексте 0 находок, на английском STL004",
                "verdict": "не ставить гейтом на русский корпус; взять как чеклист"}),
    dict(id="kb:pass14-systemone-ecosystem", label="Экосистема SystemOne: наша Laya в открытом контракте (/v1/systemone) с чужими движками",
         type="topic", priority=2, status="studied", studied="2026-09-30",
         file="knowledge-base/Pass14-SystemOne-Ecosystem-Laya-sys1-Decis-2026.md",
         props={"laya": 1.1762, "our_model": "convaiinnovations/laya-multilingual (mmBERT-base 322M, apache-2.0)",
                "runners": "alvarobartt/sys1 48★, chaitin/Decis 7★, aleskxyz/kev-onnx 6★, org2AI/wald-4b 5★",
                "live_probe": "наш 127.0.0.1:8731/v1/systemone → 404; /health → собственный формат",
                "take": "переход на контракт даёт смену движка без правки клиентов и внешние бенчмарки"}),
    dict(id="kb:pass14-reason-in-code", label="«Reason in code, decide with Jeff» — решатель это классификатор, не планировщик",
         type="topic", priority=2, status="studied", studied="2026-09-30",
         file="knowledge-base/Pass14-Jeff-Tiny-Calibrated-Decision-Models-2026.md",
         props={"laya": 1.3070, "finding": "формулировка вариантов меняет исход (15 → 23 перехода); прогноз у решателя = случайный",
                "implication": "строки в laya_bridge score — часть измерения, а не оформление"}),
    dict(id="kb:pass14-autojev", label="AutoJev/JevBench — рецепт обучения решателя (full-weight, 1 эпоха, одна температура калибровки)",
         type="topic", priority=3, status="studied", studied="2026-09-30",
         file="knowledge-base/Pass14-SystemOne-Ecosystem-Laya-sys1-Decis-2026.md",
         props={"laya": 1.0788, "repo": "denis-pplx/autojev", "stars": 111, "license": "MIT",
                "recipe": "fine-tune → одна подогнанная температура → выбор чекпойнта на dev, никогда на панели бенчмарка"}),
]
d["nodes"].extend(NODES)

EDGES = [
    ("kb:pass14-jeff", "kb:pass8-jevstiller", "provides_calibration_alternative",
     "Jevstiller: пороги суть point estimates; экосистема меряет судью калибровкой (Wald ECE 0.041) и перцентилями задержки"),
    ("kb:pass14-jeff", "protocol:professor", "candidate_for_decision_engine",
     "второй движок судьи после Laya: 463 мс/решение на CPU, типы choice/noul/score"),
    ("kb:pass14-reason-in-code", "kb:pass14-jeff", "evidence_from",
     "границы класса: классификация работает, прогноз/рассуждение — нет (BBH 64 против 94.3)"),
    ("kb:pass14-autojev", "kb:pass14-jeff", "provides_training_recipe_for",
     "Jeff — форк AutoJev: full-weight fine-tune, 1 эпоха, cross-entropy по буквам, затем одна температура калибровки"),
    ("kb:pass14-systemone-ecosystem", "kb:pass8-jevacpp", "extends",
     "jeva.cpp — одиночный JEV-совместимый сервер; SystemOne — контракт, вокруг которого уже 4+ сервера и официальный SDK"),
    ("kb:pass14-systemone-ecosystem", "protocol:professor", "recommends_contract",
     "перейти на /v1/systemone: смена движка судьи без правки клиентов + внешние бенчмарки для валидации"),
    ("kb:pass14-seiso", "protocol:grades", "evidences",
     "измерено: 5 stable из 26 правил по умолчанию, языковые лексиконы только EN/ZH/JA → русский корпус не полицеится"),
    ("kb:pass14-seiso", "kb:pass14-xscraper", "shared_pattern",
     "оба класса «звезда/бейдж ≠ проверенная поставка»: seiso подтверждён тремя реестрами, x-scraper — 404 в GitHub и npm"),
    ("kb:pass14-xscraper", "protocol:professor", "closes_known_gap_unusable_in_cron",
     "закрывает тупик site:x.com (Brave 429), но требует ручного входа → только при живом операторе"),
    ("kb:pass14-xscraper", "protocol:grades", "evidences",
     "код с несуществующим источником поставки читал бы нашу X-сессию — третий случай проверки провенанса"),
    ("kb:pass14-intentrouter", "protocol:professor", "provides_formalism_for",
     "вердикт как {constraint, verdict met|not_met|not_checkable, pointer path:line} + правило одного вопроса"),
    ("kb:pass14-intentrouter", "kb:pass8-jevstiller", "shares_contract_idea",
     "оба заменяют «доказательство на слово» машинно-проверяемым контрактом перед исполнением"),
]
for f, t, rel, why in EDGES:
    d["edges"].append({"from": f, "to": t, "rel": rel, "why": why})

d["meta"]["updated"] = "2026-09-30"
d["meta"]["note"] = ("Граф знаний базы knowledge-base/. Обновлён проходом профессора 14 (2026-09-30, cron 22:3x): "
                     "очередь — свежие вендор-клоны дня (jeff/seiso/x-scraper-no-api/intent-router) + найденная "
                     "экосистема SystemOne, в которой наша Laya — публичный движок. 7 тем, laya-скоринг живым сервисом.")
d["meta"]["last_pass"] = ("professor-2026-09-30-22:35 (проход 14): 7 тем, 🔴 в Учебнике на входе 0; очередь взята "
                          "из вендор-клонов 30.09 и живого поиска. Живые прогоны: laya_bridge score (7 тем), seiso 0.3.0, "
                          "GitHub/HF/registry API, probe /v1/systemone.")
d["meta"]["textbook_status"] = ("Учебник.md: живых 🔴 — 0 (служебные совпадения: легенда, заготовка-команда, исторические разделы). "
                                "Раздел «проход 14» добавлен с 7 темами 🟢.")
d["stats"]["nodes"] = len(d["nodes"])
d["stats"]["edges"] = len(d["edges"])
d["stats"]["updated"] = "2026-09-30"
d["stats"]["added_this_pass"] = {"nodes": len(NODES), "edges": len(EDGES)}
json.dump(d, open(GRAPH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"GRAPH ok: nodes={d['stats']['nodes']} edges={d['stats']['edges']} (+{len(NODES)}/+{len(EDGES)})")

# ---------- 2. WIKI ----------
w = open(WIKI, encoding="utf-8").read()
shutil.copy2(WIKI, f"{WIKI}.bak-prof-{STAMP}")
anchor = "## 🆕 Проход 2026-09-29 (проход 11"
assert anchor in w, "якорь WIKI не найден"
section = """## 🆕 Проход 2026-09-30 (проход 14, cron 22:35 → 23:xx): 7 тем — свежие инструменты дня и экосистема вокруг нашего судьи

Контекст: **🔴-тем в Учебнике — 0** (очередь дайджеста pass8 закрыта проходом 13). Живая очередь на этот проход
нашлась **не в Учебнике, а на диске и в API**: 30.09 в `vendors/` появились четыре неизученных клона
(`jeff`, `seiso`, `x-scraper-no-api`, `intent-router`), а поиск GitHub API открыл целое семейство
`/v1/systemone`-решателей. Все темы — со живой проверкой источника (GitHub/HF/реестры/probe).

| Тема | laya | Файл | Ключевое |
|---|---|---|---|
| x-scraper-no-api | **1.6583** | [Pass14-X-Scraper-No-API-Session-Scraping-2026.md](Pass14-X-Scraper-No-API-Session-Scraping-2026.md) | закрывает тупик `site:x.com` (Brave 429), но **поставка не подтверждена**: GitHub и npm отдают 404, есть только zip; `login` требует человека → **в cron неприменим** |
| Jeff (firelex/jeff 1 176★ MIT) | **1.5509** | [Pass14-Jeff-Tiny-Calibrated-Decision-Models-2026.md](Pass14-Jeff-Tiny-Calibrated-Decision-Models-2026.md) | 0.8B-решатель: 22 мс GPU / **463 мс CPU**, на классификации ≈ Jev (Financial PhraseBank 96.4, RAGTruth 86.1), на рассуждении провал (BBH 64 против 94.3); локально лежит **только голова решения** (readout 522 КБ + хешированный провенанс) |
| Intent-Router (427★ MIT) | **1.4930** | [Pass14-Intent-Router-IntentSpec-Compiler-2026.md](Pass14-Intent-Router-IntentSpec-Compiler-2026.md) | `IntentSpec` до ответа, вердикт `{constraint, verdict, pointer path:line}`; эвалы N=5 bare / N=3 skill, ветка отказа кеша 3/3 против 0/5 |
| Seiso (153★ MIT, Rust) | **1.4491** | [Pass14-Seiso-Markdown-Convention-Linter-2026.md](Pass14-Seiso-Markdown-Convention-Linter-2026.md) | **живой прогон 0.3.0**: на русском тексте 0 находок, на английском двойнике — STL004; stable всего **5 правил из 26**, лексиконы только EN/ZH/JA |
| Экосистема SystemOne | **1.1762** | [Pass14-SystemOne-Ecosystem-Laya-sys1-Decis-2026.md](Pass14-SystemOne-Ecosystem-Laya-sys1-Decis-2026.md) | **наша Laya — публичная `convaiinnovations/laya-multilingual`**; есть контракт `/v1/systemone` и 4+ чужих сервера (sys1 48★ Rust, Decis 7★ с docker-образами движков, kev-onnx 6★, wald-4b 5★); наш сервис отвечает **404** на контракт |
| «Reason in code, decide with Jeff» | **1.3070** | [Pass14-Jeff-…](Pass14-Jeff-Tiny-Calibrated-Decision-Models-2026.md) | решатель — классификатор, не планировщик; формулировка вариантов меняет исход (15 → 23 перехода) |
| AutoJev / JevBench | **1.0788** | [Pass14-SystemOne-…](Pass14-SystemOne-Ecosystem-Laya-sys1-Decis-2026.md) | рецепт: full-weight fine-tune, 1 эпоха, затем **одна подогнанная температура калибровки**, чекпойнт только на dev |

**Сквозные выводы прохода 14**
1. **У нашего судьи есть публичный контракт — и мы на нём не говорим.** Laya — открытая модель, а `/v1/systemone`
   — открытый контракт с чужими серверами; наш `127.0.0.1:8731` отвечает своим форматом и 404 на контракт.
   Переход = смена движка судьи без правки клиентов + внешние бенчмарки вместо самозамеров.
2. **«Проверка провенанса» стала регулярной находкой.** x-scraper: GitHub и npm — 404 (третий случай класса
   «бейдж ≠ поставка» после mainline/Mnemovela/caveman); seiso: подтверждён тремя реестрами; Jeff: код и веса
   у разных владельцев (`firelex/jeff` против `mstrasser/Jeff*`).
3. **Язык — скрытая граница инструментов для агентов.** Seiso ловит остатки разговора и устаревающие значения —
   ровно наши дефекты — но только в английском/китайском/японском. Наш русский корпус остаётся без автопроверки.
4. **Границы класса решателя теперь количественные.** Маленькая калиброванная модель годится для «отнести
   к категории», не годится для «сделать вывод»; и порог у неё — эвристика (Jevstiller, проход 13).

**Граф:** `knowledge-graph.json` — **+7 узлов, +11 рёбер** → 97 узлов / 156 рёбер (бэкап `.bak-prof-{STAMP}`).
"""
section = section.replace("{STAMP}", STAMP)
w = w.replace(anchor, section + "\n" + anchor, 1)
open(WIKI, "w", encoding="utf-8").write(w)
print("WIKI ok")

# ---------- 3. УЧЕБНИК ----------
tb = open(TEXTBOOK, encoding="utf-8").read()
shutil.copy2(TEXTBOOK, f"{TEXTBOOK}.bak-prof-{STAMP}")
before_red = tb.count("🔴")

rows = [
    ("x-scraper-no-api", "Pass14-X-Scraper-No-API-Session-Scraping-2026.md", 1.6583, 1, "kb:pass14-xscraper",
     "self-hosted сбор постов X через Playwright и живую сессию; поставка 404 (GitHub/npm) → не ставить, в cron невозможен (ручной вход)"),
    ("Jeff — крошечные калиброванные решатели (Qwen3.5-0.8B/2B, Gemma4) с /v1/systemone", "Pass14-Jeff-Tiny-Calibrated-Decision-Models-2026.md", 1.5509, 1, "kb:pass14-jeff",
     "1 176★ MIT; 463 мс/решение на CPU; на классификации ≈ Jev, на рассуждении провал; локально только голова решения с хешированным провенансом"),
    ("Intent-Router — типизированный IntentSpec вместо брифинга в прозе (427★ MIT)", "Pass14-Intent-Router-IntentSpec-Compiler-2026.md", 1.4930, 2, "kb:pass14-intentrouter",
     "спека до ответа, вердикт {constraint, verdict, pointer path:line}, правило одного вопроса; эвалы N=3 против N=5"),
    ("Seiso — линтер конвенции Markdown для ИИ-документации (153★ MIT, Rust)", "Pass14-Seiso-Markdown-Convention-Linter-2026.md", 1.4491, 2, "kb:pass14-seiso",
     "живой прогон 0.3.0: 5 stable правил из 26, на русском 0 находок, на английском двойнике STL004; берём как чеклист, не как гейт"),
    ("Экосистема SystemOne: наша Laya как публичный движок (sys1, Decis, kev-onnx, wald-4b)", "Pass14-SystemOne-Ecosystem-Laya-sys1-Decis-2026.md", 1.1762, 2, "kb:pass14-systemone-ecosystem",
     "наш 8731 отвечает 404 на /v1/systemone; контракт даёт смену движка без правки клиентов и внешние бенчмарки"),
    ("«Reason in code, decide with Jeff» — решатель есть классификатор, не планировщик", "Pass14-Jeff-Tiny-Calibrated-Decision-Models-2026.md", 1.3070, 2, "kb:pass14-reason-in-code",
     "формулировка вариантов меняет исход (15 → 23); прогноз у решателя = случайный → строки в laya_bridge score суть часть измерения"),
    ("AutoJev / JevBench — рецепт обучения внешнего судьи (111★ MIT)", "Pass14-SystemOne-Ecosystem-Laya-sys1-Decis-2026.md", 1.0788, 3, "kb:pass14-autojev",
     "full-weight fine-tune, 1 эпоха, одна подогнанная температура калибровки, чекпойнт только на dev"),
]
lines = []
for title, f, laya, prio, node, note in rows:
    lines.append(f"- [x] [{title}]({f}) — 🟢 #professor:2026-09-30 #priority:{prio} #laya:{laya:.4f} #source:pass14 #node:{node}")
    lines.append(f"  - {note}")

sec = ["",
       "## 📚 Изучено Агентом-Профессором — 2026-09-30 (проход 14, cron 22:35 → 23:xx): 7 тем, 🔴 = 0 на входе",
       "",
       f"> **Замер на входе:** 🔴-тем в Учебнике — **0** (служебные совпадения: легенда строк 12–13, заготовка-команда,",
       f"> исторические разделы). Очередь взята **не из Учебника**: четыре неизученных вендор-клона 30.09",
       f"> (`jeff`, `seiso`, `x-scraper-no-api`, `intent-router`) + открытое живым поиском семейство `/v1/systemone`.",
       f"> **Laya-скоринг (шаг 3 задания, живой прогон 30.09 22:3x, тёплый сервис `127.0.0.1:8731`, `/health` → ok,",
       f"> device cpu, контекст «рой агентов-кодеров, локальные LLM, UI-гейты, самообучение роя»):** x-scraper **1.6583** ·",
       f"> Jeff **1.5509** · Intent-Router **1.4930** · Seiso **1.4491** · «Reason in code» **1.3070** ·",
       f"> внешний судья на Jeff **1.1762** · AutoJev/JevBench **1.0788**. Ниже 0.8 — ни одной темы.",
       f"> **Главная находка:** наша `laya-multilingual` — публичная модель `convaiinnovations/laya-multilingual`,",
       f"> и она **уже включена чужими серверами** (sys1, Decis), а наш сервис на `/v1/systemone` отвечает **404**.",
       f"> **Живые проверки:** laya_bridge score (7 тем, 1 вызов), `uv tool run --from seiso seiso 0.3.0` (прогон на",
       f"> пробном файле RU/EN), GitHub API (12 репозиториев + поиск), HF API (модели Jeff/Laya/KEV),",
       f"> crates/PyPI/npm registry, probe `/v1/systemone` на нашем порту 8731.",
       f"> **Граф:** +7 узлов, +11 рёбер → **97 узлов / 156 рёбер** (бэкап `.bak-prof-{STAMP}`).",
       f"> Законы записи: Учебник/WIKI/граф — read-modify-write с бэкапом; `journal.md` — **только append**.",
       ""]
sec = [s.replace("{STAMP}", STAMP) for s in sec]
sec.extend(lines)
sec.append("")
tb = tb.rstrip("\n") + "\n" + "\n".join(sec)
open(TEXTBOOK, "w", encoding="utf-8").write(tb)
print(f"TEXTBOOK ok: 🔴 before={before_red} after={tb.count('🔴')} lines={len(tb.splitlines())}")
