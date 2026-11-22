#!/usr/bin/env python3
"""Подбор лучшей схемы ролей по замерам (владелец, 22.11.2026).

Читает state/role_runs.jsonl (замеры каждого прогона роли), считает по паре
(роль, модель): успешность, длительность, размер отчёта. Печатает таблицу и
рекомендует лучшую модель для каждой роли.

  python3 role_score.py             # таблица + рекомендации
  python3 role_score.py --json      # машинный вывод
  python3 role_score.py --apply     # записать рекомендации в rotation.json (scheme)
"""
import json
import os
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path("/home/thomas/LivingCode")
RUNS = ROOT / "state" / "role_runs.jsonl"
ROT = ROOT / "orchestration" / "rotation.json"


def load_rows():
    if not RUNS.is_file():
        return []
    rows = []
    for line in RUNS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def score(rows):
    buckets = defaultdict(list)
    for r in rows:
        buckets[(r.get("role") or "?", r.get("model") or "?")].append(r)
    table = {}
    for (role, model), rs in buckets.items():
        ok = [x for x in rs if x.get("rc") == 0]
        durs = [x.get("duration_s") or 0 for x in ok]
        sizes = [x.get("report_bytes") or 0 for x in ok]
        table[(role, model)] = {
            "runs": len(rs),
            "ok": len(ok),
            "ok_rate": round(len(ok) / len(rs), 3) if rs else 0.0,
            "med_duration_s": round(statistics.median(durs), 1) if durs else None,
            "med_report_bytes": int(statistics.median(sizes)) if sizes else 0,
        }
    return table


def recommend(table):
    by_role = defaultdict(list)
    for (role, model), s in table.items():
        by_role[role].append((model, s))
    rec = {}
    for role, items in by_role.items():
        # успешность 60%, отчёт 25%, скорость 15% (нормируем по лучшей в роли)
        best_dur = min((s["med_duration_s"] or 1e9) for _, s in items) or 1
        best_size = max((s["med_report_bytes"] or 0) for _, s in items) or 1
        def val(model, s):
            speed = 1 - min(1.0, ((s["med_duration_s"] or best_dur) - best_dur) / max(best_dur, 1))
            quality = min(1.0, (s["med_report_bytes"] or 0) / best_size) if best_size else 0
            return 0.60 * s["ok_rate"] + 0.25 * quality + 0.15 * speed
        scored = sorted(((val(m, s), m, s) for m, s in items), reverse=True)
        rec[role] = {"best_model": scored[0][1], "score": round(scored[0][0], 3),
                     "candidates": [{"model": m, "score": round(v, 3), **s} for v, m, s in scored]}
    return rec


def main():
    args = sys.argv[1:]
    rows = load_rows()
    table = score(rows)
    rec = recommend(table)
    if "--json" in args:
        print(json.dumps({"rows": len(rows),
                          "table": {f"{r}|{m}": s for (r, m), s in table.items()},
                          "recommend": rec}, ensure_ascii=False, indent=2))
        return 0
    print(f"замеров: {len(rows)}  (state/role_runs.jsonl)")
    if not rows:
        print("замеров пока нет — прогоны ещё не измерились")
        return 0
    print(f"\n{'роль':26} {'модель':38} {'прогонов':>8} {'ok':>4} {'ok%':>6} {'сек':>7} {'отчёт':>7}")
    print("-" * 104)
    for (role, model), s in sorted(table.items(), key=lambda kv: (kv[0][0], -kv[1]["ok_rate"])):
        print(f"{role[:25]:26} {model[:37]:38} {s['runs']:>8} {s['ok']:>4} "
              f"{s['ok_rate']*100:>5.0f}% {str(s['med_duration_s'] or '-'):>7} {s['med_report_bytes']:>7}")
    print("\n=== рекомендация (схема) ===")
    for role, r in sorted(rec.items()):
        cands = " | ".join(f"{c['model'].split('/')[-1]}:{c['score']}" for c in r["candidates"])
        print(f"{role[:28]:30} → {r['best_model']:38} [{cands}]")
    if "--apply" in args:
        rot = json.loads(ROT.read_text(encoding="utf-8")) if ROT.is_file() else {}
        rot.setdefault("models", [])
        scheme = rot.get("scheme") or {}
        for role, r in rec.items():
            if r["best_model"] in rot.get("models", []):
                scheme[role] = r["best_model"]
        rot["scheme"] = scheme
        rot["experiment"] = not scheme
        ROT.write_text(json.dumps(rot, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nscheme записан в {ROT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
