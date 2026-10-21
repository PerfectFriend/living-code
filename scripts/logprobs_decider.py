#!/usr/bin/env python3
"""logprobs_decider — «Jev-like» типизированные решения без jev-модели.

Рецепт (подтверждён внешними источниками 24–26.09.2026, см.
textbook/AI-Engineering-News-2026-09-27.md §3):
  1. опции нумеруются/буквуются в промпте;
  2. промпт заканчивается НАЧАЛОМ ответа ассистента («Ответ: »);
  3. запрос: max_tokens=1, logprobs=true, top_logprobs=N;
  4. вероятности читаются из логитов ПЕРВОГО токена и нормируются по опциям.

Питфолл из практики (privatemode.ai, 24.09.2026): на vLLM `top_logprobs` отдаёт
распределение ДО маскировки (форматирующие токены съедают топ-слоты, опции
выпадают в «0 %») — там нужен `logprob_token_ids`. Для llama.cpp / OpenAI-совместимых
эндпоинтов top_logprobs достаточно, но опции должны быть однобуквенными.

Использование:
  logprobs_decider.py decide --state "текст состояния" \
      --question "Какова категория находки?" --options "kritichno,sredne,nizko"
  logprobs_decider.py score --state-context "контекст" < строки_по_одной
API-ключ и base_url берутся из ~/.hermes/.env (NVIDIA_API_KEY) или из
переменных окружения OPENAI_API_KEY / OPENAI_BASE_URL.
"""
import argparse
import json
import math
import os
import re
import sys
import urllib.request

ENV_FILE = os.path.expanduser("~/.hermes/.env")
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# GLM-семейство (приказ владельца 21.10.2026). Взят именно -flash: проверено
# 21.10.2026, NVIDIA-эндпоинт отдаёт logprobs ТОЛЬКО на z-ai/glm-5.3-flash —
# нечёткий z-ai/glm-5.3 отвечает, но без logprobs («logprobs отсутствуют»),
# а moonshotai/kimi-k3 — HTTP 410 Gone. Не проверять «на глаз»: decider
# ломается молча (normalize_options → None).
DEFAULT_MODEL = "z-ai/glm-5.3-flash"


def load_env():
    """Читает ~/.hermes/.env, не печатая значения."""
    env = {}
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def resolve_endpoint(args, env):
    base = (args.base_url or os.environ.get("OPENAI_BASE_URL")
            or env.get("OPENAI_BASE_URL") or "https://integrate.api.nvidia.com/v1")
    key = (os.environ.get("NVIDIA_API_KEY") or env.get("NVIDIA_API_KEY")
           or os.environ.get("OPENAI_API_KEY") or env.get("OPENAI_API_KEY") or "")
    return base.rstrip("/"), key


def ask(prompt, base, key, model, timeout=60, top_logprobs=20):
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 1,
        "temperature": 0,
        "logprobs": True,
        "top_logprobs": top_logprobs,
    }).encode()
    req = urllib.request.Request(
        base + "/chat/completions", data=body,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))


def normalize_options(resp, options):
    """Нормированная вероятность каждой опции по логитам первого токена."""
    try:
        lp = resp["choices"][0]["logprobs"]["content"][0]
    except (KeyError, IndexError, TypeError):
        return None, None
    top = lp.get("top_logprobs") or []
    raw = {}
    for e in top:
        tok = (e.get("token") or "").strip().upper()
        if tok and len(tok) == 1 and tok in LETTERS:
            raw[tok] = max(raw.get(tok, -1e9), e["logprob"])
    picked = (lp.get("token") or "").strip().upper()
    if picked and picked not in raw and lp.get("logprob") is not None:
        raw[picked] = lp["logprob"]
    if not raw:
        return None, picked
    keys = []
    for i in range(len(options)):
        keys.append(LETTERS[i])
    vals = {k: raw.get(k) for k in keys}
    avail = {k: v for k, v in vals.items() if v is not None}
    if not avail:
        return None, picked
    m = max(avail.values())
    exps = {k: math.exp(v - m) for k, v in avail.items()}
    s = sum(exps.values())
    probs = {options[LETTERS.index(k)]: round(exps[k] / s, 4) for k in exps}
    best = max(probs.items(), key=lambda x: x[1])
    # confidence нормируем как у Jev/Laya: 1 = уверен, 0 = все опции равны
    n = len(options)
    conf = round((best[1] - 1.0 / n) / (1.0 - 1.0 / n), 4) if n > 1 else 1.0
    return {"choice": best[0], "confidence": conf, "probs": probs,
            "raw_first_token": picked}, picked


def build_prompt(state, question, options):
    lines = [f"State: {state}", f"Question: {question}"]
    for i, o in enumerate(options):
        lines.append(f"[{LETTERS[i]}] {o}")
    lines.append("Answer with the letter of the best option only.")
    lines.append("Answer:")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description="Jev-like decider через logprobs")
    p.add_argument("mode", choices=["decide", "score"])
    p.add_argument("--state", default="")
    p.add_argument("--state-context", default="")
    p.add_argument("--question", default="Which option fits best?")
    p.add_argument("--options", default="yes,no")
    p.add_argument("--model", default=os.environ.get("DECIDER_MODEL", DEFAULT_MODEL))
    p.add_argument("--base-url", default=None)
    p.add_argument("--file", default=None)
    args = p.parse_args()

    env = load_env()
    base, key = resolve_endpoint(args, env)
    if not key:
        print(json.dumps({"error": "нет API-ключа (NVIDIA_API_KEY/OPENAI_API_KEY)"}))
        return 2

    if args.mode == "decide":
        options = [o.strip() for o in args.options.split(",") if o.strip()]
        prompt = build_prompt(args.state, args.question, options)
        try:
            resp = ask(prompt, base, key, args.model)
        except Exception as e:
            print(json.dumps({"error": f"request_failed: {e}"}))
            return 1
        res, _ = normalize_options(resp, options)
        if not res:
            print(json.dumps({"error": "logprobs отсутствуют в ответе",
                              "model": resp.get("model")}))
            return 1
        res["model"] = resp.get("model")
        print(json.dumps(res, ensure_ascii=False))
        return 0

    # score: строки со stdin/файла → вероятность «релевантно» построчно
    if args.file:
        text = open(args.file, encoding="utf-8", errors="replace").read()
    else:
        text = sys.stdin.read()
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()][:30]
    if not lines:
        print(json.dumps({"error": "нет строк"}))
        return 1
    items = []
    for ln in lines:
        state = f"Контекст: {args.state_context}\nЗапись: {ln}" if args.state_context else ln
        prompt = build_prompt(state, args.question, ["irrelevant", "relevant"])
        res = None
        try:
            resp = ask(prompt, base, key, args.model)
            res, _ = normalize_options(resp, ["irrelevant", "relevant"])
        except Exception as e:
            res = None
        if isinstance(res, dict):
            items.append({"text": ln[:120], "p_relevant": res.get("probs", {}).get("relevant"),
                          "choice": res.get("choice"), "confidence": res.get("confidence")})
        else:
            items.append({"text": ln[:120], "error": "no_logprobs"})
    print(json.dumps({"items": items, "model": args.model}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
