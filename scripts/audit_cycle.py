#!/usr/bin/env python3
"""audit_cycle.py — замыкающий цикл внешнего аудита Протокола Живого Кода.

refresh: зеркало -> аудит -> машинная сверка -> дефект-реестр (+узлы графа) -> вердикт.
check:   быстрая проверка свежести аудита и наличия подтверждённых P0 (без сети).

Коды выхода check: 0 — аудит свежий и P0 нет; 1 — есть подтверждённый P0;
2 — аудита нет или он устарел.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ORC = Path.home() / "LivingCode" / "orchestration"
SCRIPTS = ORC / "scripts"
STATE_DIR = ORC / "state"
VERDICT_FILE = STATE_DIR / "external_audit.json"
CYCLE_STATE = STATE_DIR / "audit_cycle.json"
DEFECTS_FILE = STATE_DIR / "audit_defects.json"
PUBLIC_DOCS = ORC / "public-repo" / "docs" / "audits"
REPORTS = Path.home() / "LivingCode" / "reports"
WRAPPER = SCRIPTS / "living_code_agent_wrapper.py"
PROMPT = SCRIPTS / "wrappers" / "prompts" / "cloud_auditor.txt"
GATE = SCRIPTS / "external_audit_gate.py"


def log(msg: str) -> None:
    print(f"[audit_cycle] {msg}", flush=True)


def run(cmd, timeout=1800, cwd=None):
    """Запуск команды. Таймаут НЕ роняет весь цикл: возвращаем rc=124 + partial output.

    Всегда возвращает (rc, stdout, stderr).
    """
    def _dec(x):
        if isinstance(x, bytes):
            return x.decode("utf-8", "ignore")
        return x or ""

    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return p.returncode, (p.stdout or ""), (p.stderr or "")
    except subprocess.TimeoutExpired as exc:
        return 124, _dec(exc.stdout), _dec(exc.stderr) + f"\n[таймаут {timeout}s]"
    except Exception as exc:
        return 125, "", f"{type(exc).__name__}: {exc}"


def verdict_state() -> dict:
    try:
        return json.loads(VERDICT_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def age_hours(state: dict) -> float:
    try:
        gen = datetime.fromisoformat(state["generated"])
        return (datetime.now().astimezone() - gen).total_seconds() / 3600.0
    except Exception:
        return 1e9


def open_defects() -> int:
    try:
        reg = json.loads(DEFECTS_FILE.read_text(encoding="utf-8"))
        return sum(1 for d in reg.get("defects", []) if d.get("status") == "open")
    except Exception:
        return 0


def cmd_check(args) -> int:
    st = verdict_state()
    if not st:
        log("⛔ внешнего аудита нет (нет state/external_audit.json)")
        return 2
    age = age_hours(st)
    p0 = int(st.get("confirmed_p0", 0))
    log(
        f"аудит: {st.get('report')} | возраст {age:.1f} ч | P0: {p0} | "
        f"открытых дефектов: {open_defects()}"
    )
    if age > args.max_age_hours:
        log(f"⛔ аудит устарел (>{args.max_age_hours} ч)")
        return 2
    if p0 > 0:
        log("⛔ есть подтверждённые P0 — цикл не замыкается")
        return 1
    log("✅ внешний аудит принят")
    return 0


def latest_report(since: float):
    if not REPORTS.exists():
        return None
    # Только отчёты аудитора ПРОТОКОЛА: штатный аудитор проектов пишет auditor-*.md
    cands = [p for p in REPORTS.glob("protocol-auditor-*.md") if p.stat().st_mtime >= since]
    if not cands:
        return None
    return max(cands, key=lambda p: p.stat().st_mtime)


def cmd_refresh(args) -> int:
    started = time.time()
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    PUBLIC_DOCS.mkdir(parents=True, exist_ok=True)

    if not args.skip_mirror:
        rc, out, err = run([sys.executable, str(GATE), "mirror"], timeout=600)
        last = out.strip().splitlines()[-1] if out.strip() else ""
        log(f"зеркало: rc={rc} {last}")

    model = args.model
    if model:
        prompt = PROMPT.read_text(encoding="utf-8")
        env = dict(os.environ)
        env["LIVING_CODE_ROLE"] = "Внешний аудитор"
        env["LIVING_CODE_CRON_BUDGET"] = str(args.budget)
        env.pop("LIVING_CODE_TELEGRAM", None)
        cmd = [sys.executable, str(WRAPPER), prompt, "None", model, "nvidia"]
        log(f"запускаю аудит моделью {model} (бюджет {args.budget} с)…")
        rc, out, err = run(cmd, timeout=args.budget + 120, cwd=str(ORC))
        log(f"агент-аудитор: rc={rc}" + (" (таймаут — ищу отчёт)" if rc == 124 else ""))
        # отчёт ищем даже после таймаута: агент мог дописать файл до убийства
        rep = latest_report(started - 5)
        if rep is None:
            # запасной путь: финальный ответ агента из stdout -> файл отчёта
            body = "\n".join(
                line for line in out.splitlines()
                if line.strip() and line.strip() != "Success with Hermes!"
            )
            if body.strip():
                stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
                rep = REPORTS / f"protocol-auditor-{stamp}.md"
                rep.parent.mkdir(parents=True, exist_ok=True)
                rep.write_text(body, encoding="utf-8")
                log(f"отчёт восстановлен из финального ответа агента: {rep}")
            else:
                log("⛔ агент не оставил отчёта (ни файла, ни ответа)")
                save_cycle_state({"ok": False, "error": "no_report", "rc": rc})
                return 2
        stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
        dest = PUBLIC_DOCS / f"cloud-audit-{stamp}.md"
        shutil.copy2(rep, dest)
        log(f"отчёт сохранён: {dest}")
        report = dest
    else:
        report = latest_report(0)
        if report is None:
            log("⛔ нет ни одного отчёта аудита")
            return 2
        log(f"использую существующий отчёт: {report}")

    rc, out, err = run([sys.executable, str(GATE), "verify", str(report)], timeout=600)
    lines = out.strip().splitlines()
    log(f"машинная сверка: rc={rc} {lines[1] if len(lines) > 1 else ''}")

    rc, out, err = run([sys.executable, str(SCRIPTS / "audit_defects.py"), "--kg"], timeout=300)
    last = out.strip().splitlines()[-1] if out.strip() else ""
    log(f"дефект-реестр: {last}")

    st = verdict_state()
    if not st.get("findings_total", 0):
        log("⚠️ аудит пуст (0 находок) — вердикт считается деградированным, "
            "дефекты остаются открытыми")
    state = {
        "ok": st.get("confirmed_p0", 0) == 0,
        "degraded": not st.get("findings_total", 0),
        "last_run": datetime.now().astimezone().isoformat(timespec="seconds"),
        "report": str(report),
        "confirmed_p0": st.get("confirmed_p0", 0),
        "confirmed_by_severity": st.get("confirmed_by_severity", {}),
        "findings_total": st.get("findings_total", 0),
        "open_defects": open_defects(),
        "duration_s": round(time.time() - started, 1),
    }
    save_cycle_state(state)
    log(
        f"итог: P0={state['confirmed_p0']} открытых дефектов={state['open_defects']} "
        f"за {state['duration_s']} с"
    )
    return 0 if state["ok"] else 1


def save_cycle_state(state: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    tmp = CYCLE_STATE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, CYCLE_STATE)


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--max-age-hours", type=float, default=6.0)
    c.set_defaults(fn=cmd_check)
    r = sub.add_parser("refresh")
    r.add_argument("--model", default="", help="модель для headless-аудита (пусто — без аудита)")
    r.add_argument("--budget", type=int, default=1500)
    r.add_argument("--skip-mirror", action="store_true")
    r.set_defaults(fn=cmd_refresh)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
