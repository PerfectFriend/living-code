#!/usr/bin/env python3
"""Профессор, проход 14: laya-скоринг очереди (jeff/seiso/x-scraper/intent-router) + живые метрики репо."""
import json
import subprocess
import sys

TOPICS = [
    "Jeff: крошечные калиброванные модели-решатели (Qwen3.5-0.8B/2B, Gemma4 E2B) с API /v1/systemone, типизированное решение одной прямой прогонкой за 22 мс",
    "Seiso: конвенция и линтер Markdown для документации, написанной ИИ и читаемой агентами, 27 правил (DUP, OWN, PTR, STL, VOX)",
    "x-scraper-no-api: self-hosted сбор постов X через Playwright и живую сессию браузера без API-ключа, вывод в JSON/JSONL/CSV/Markdown",
    "Intent-Router: компилятор намерения - типизированный IntentSpec, один уточняющий вопрос вместо сорока шести, проверка результата по спеку",
    "Внешний судья типизированных решений: замена эвристического порога laya калиброванной моделью Jeff для Владыки и Аудитора",
    "Reason in code, decide with Jeff: классификатор как System 1 вместо планировщика, формулировка опций решает исход",
    "JevBench hard tier и рецепт AutoJev: обучение внешнего судьи на синтетических данных локально",
]

p = subprocess.run(
    ["/home/thomas/LivingCode/orchestration/scripts/laya_bridge.py", "score",
     "--state-context", "Проекты Живого Кода: рой агентов-кодеров, локальные LLM, UI-гейты, самообучение роя"],
    input="\n".join(TOPICS), capture_output=True, text=True, timeout=600,
)
print("STDOUT:", p.stdout, flush=True)
print("STDERR:", p.stderr[:2000], flush=True)
print("RC:", p.returncode, flush=True)
