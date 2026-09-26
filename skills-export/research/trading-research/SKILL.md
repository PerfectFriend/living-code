---
name: trading-research
description: "Use when analyzing GitHub repos for trading/agentic platforms — extract architecture, identify reusable components, map to existing project."
tags: ["trading", "github", "research", "architecture", "open-source", "agentic-trading"]
author: Hermes Agent
version: 1.0.0
trigger: "Need to research a trading/AI-agent GitHub repository: understand its architecture, extract reusable components (SDK, executors, risk engines), map to an existing project, or find integration points for ParanoidX/Prediction markets"
---

# Trading Research — GitHub Repo Analysis

When you need to deeply understand an open-source trading/AI-agent repository and figure out how its components map to an existing project (e.g., GodModePolyBot, SuperGuard, ParanoidX).

## When to Use

- User says "изучи этот репо" / "check this repo" referring to a trading/AI-agent platform
- Need to extract: architecture, reusable components, adapters, SDKs
- Mapping: "как это пригодится для моего проекта" (ParanoidX, GodModePolyBot, etc.)
- Evaluating open-source trading frameworks as a foundation
- Researching competitor/existing implementations

## Quick Start (5-минутный скан)

```bash
# 1. Проверить структуру и ключевые файлы
gh repo view <owner>/<repo> --json name,description,stars,language,defaultBranchRef

# 2. Список файлов в корне и ключевых директориях
gh api repos/<owner>/<repo>/contents/ --jq '.[].name'
```

## 60-Minute Deep Dive Workflow

### Phase 1: Recon (5 мин)
```bash
# Получить README + структуру
gh repo view <owner>/<repo> --web  # открыть в браузере
# ИЛИ:
gh repo clone <owner>/<repo> -- --depth 1  # локальная копия

# Ключевые файлы для first-pass:
# - README.md, CLAUDE.md, pyproject.toml/requirements.txt
# - docs/, architecture diagrams
# - orchestration/, src/, lib/ — где бизнес-логика
```

### Phase 2: Architecture Map (10 мин)
```bash
# Дерево проекта + ключевые файлы
tree -L 3 -I '__pycache__|node_modules|.git'

# Или через GitHub API:
gh api repos/<owner>/<repo>/git/trees/<branch>?recursive=1 --jq '.tree[].path' | head -60
```

### Phase 3: Core Components (20 мин)
Ищите по шаблонам:

| Что ищем | Где искать | Зачем |
|----------|----------|-------|
| ABC/интерфейсы | `*backend*`, `*execution*`, `*adapter*` | Подмена на свой backend |
| SDK/Client | `packaging/`, `client.py`, `sdk/` | Подключение к API |
| Risk Engine | `risk/`, `*var*`, `*kelly*`, `*circuit*` | Интеграция VaR/CVaR |
| Market Data | `market_data/`, `data/`, `*feed*` | Подключение провайдеров |
| Broker API | `broker/`, `*alpaca*`, `*ibkr*`, `*robinhood*` | Торговые площадки |
| Agent Protocol | `agent*`, `protocol*`, `decide()` | Интерфейс агента |
| Tests | `tests/`, `test_*` | Проверка качества (смотри below) |

### Phase 4: Quality Check (10 мин)
```bash
# 1. Целостность тестов
find . -name test_*.py | wc -l
pytest --co -q  # посчитать тесты
pytest -v --tb=no 2>&1 | grep -E "PASSED|FAILED|ERROR" | wc -l

# 2. Мёртвые заглушки (NOTIMPLEMENTED)
grep -rn "NotImplemented" src/ dashboard/ --include="*.py" | wc -l
grep -rn "NotImplemented" src/ dashboard/ --include="*.py"

# 3. CI/CD статус
gh api repos/<owner>/<repo>/actions/runs --jq '.workflow_runs[0].conclusion'

# 4. Coverage (если есть)
pytest --cov=. --cov-report=term-missing 2>&1 | grep -E "TOTAL|Coverage"
```

### Phase 5: Integration Mapping (15 мин)
На листе бумаги или в Obsidian:
```
Repo: <name>
┌─ Reusable:
│   • <Component> → <your project module>
│   • <Pattern> → <pattern name>
├─ Replace:
│   • <Their X> → <Your Y>
└─ Reference:
    • <Concept/pattern> → link to source
```

## Red Flags (Nemotron-style)
- `NotImplemented`, `@abstractmethod`, `TODO`, `raise NotImplementedError` в core-классах
- `docker-compose.yml` со ссылкой на endpoint, которого НЕТ в API
- Pytest без `--cov` (проверить не пропустили ли)
- Отсутствие тестов для critical path (execution, broker, risk)
- `CLAUDE.md` обещает "production-ready", а в коде `if True: return "placeholder"`

## Output Template

After research, always produce a structured entry in the textbook with:

```markdown
### <Section Name> (priority: N)

- [status] [Title](filename.md) — 🟢 #researcher:YYYY-MM-DD
  - **Repo:** https://github.com/owner/repo (⭐ count)
  - **Key Components:** component1, component2, ...
  - **Integration:** как подключить к твоему проекту
  - **Quality:** N/N tests passing | M NotImplementedError | coverage X%
  - **Инсайты:** 3-5 пунктов почему пригодится
```

## References

- `references/repo-analysis-template.md` — шаблон для быстрой аналитики
- `references/quality-checklist.md` — чеклист проверки "не RC" перед заявлением о готовности