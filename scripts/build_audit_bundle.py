#!/usr/bin/env python3
"""build_audit_bundle.py — текстовый бандл кода протокола для облачного аудита.

Собирает в одном .txt файле содержимое файлов протокола (scripts, промпты, конфиги
ролей, state), чтобы веб-модель (Gemini/Claude/Grok) могла прочитать код целиком.
Секреты и огромные файлы исключаются: бандл уходит в облако.

Использование:
    python3 build_audit_bundle.py --out /path/bundle.txt [--max-file-kb 200]
"""
import argparse
import json
import os
import re
from pathlib import Path

ORC = Path.home() / "LivingCode" / "orchestration"
SKIP_NAMES = {"_secrets.py", "index.lock"}
SKIP_DIR_PARTS = {".git", "node_modules", "__pycache__", "logs", "journal"}
MAX_DEFAULT_KB = 200


EXCLUDE_GLOBS: list[str] = []


def excluded(rel: str) -> bool:
    import fnmatch
    return any(fnmatch.fnmatch(rel, g) for g in EXCLUDE_GLOBS)


def iter_files():
    roots = [
        (ORC / "scripts", (".py", ".sh", ".txt")),
        (ORC / "prompts", (".md",)),
    ]
    singles = [ORC / "roster.json", ORC / "rotation.json"]
    for base, exts in roots:
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.suffix not in exts:
                continue
            if p.name in SKIP_NAMES:
                continue
            if any(part in SKIP_DIR_PARTS for part in p.parts):
                continue
            yield p
    for p in singles:
        if p.exists():
            yield p
    state = ORC / "state"
    if state.exists():
        for p in sorted(state.glob("*.json")):
            if p.name in SKIP_NAMES:
                continue
            yield p


# Литеральные секреты редактируем, а не пропускаем файл: аудитор должен видеть код.
SECRET_RE = re.compile(
    r"(?i)\b([A-Za-z_]*(?:TOKEN|API_KEY|SECRET|PASSWORD)[A-Za-z_]*)\s*=\s*(['\"])([^'\"\s]{20,})\2"
)


def redact_secrets(text: str) -> tuple[str, int]:
    hits = 0

    def _rep(m):
        nonlocal hits
        hits += 1
        return f"{m.group(1)}={m.group(2)}***REDACTED***{m.group(2)}"

    return SECRET_RE.sub(_rep, text), hits


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/home/thomas/.hermes/cache/scratch/audit/protocol-bundle.txt")
    ap.add_argument("--max-file-kb", type=int, default=MAX_DEFAULT_KB)
    ap.add_argument("--exclude", action="append", default=[],
                    help="glob по пути относительно orchestration (можно повторять)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    EXCLUDE_GLOBS[:] = args.exclude
    limit = args.max_file_kb * 1024
    chunks, names, skipped, redacted = [], [], [], []
    for p in iter_files():
        try:
            size = p.stat().st_size
        except OSError:
            continue
        if size > limit:
            skipped.append(f"{p.relative_to(ORC)} ({size // 1024} КБ — слишком большой)")
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        text, n_red = redact_secrets(text)
        if n_red:
            redacted.append(f"{p.relative_to(ORC)} ({n_red} литерал(ов) секретов редактировано)")
        rel = p.relative_to(ORC)
        if excluded(str(rel)):
            skipped.append(f"{rel} (исключён фильтром)")
            continue
        chunks.append(f"\n\n===== FILE: {rel} =====\n{text.rstrip()}\n")
        names.append(str(rel))
    body = (
        "# Бандл кода Протокола Живого Кода\n"
        f"# файлов: {len(names)} | корень: /home/thomas/LivingCode/{ORC.name}\n"
        "# каждый файл начинается с '===== FILE: <путь> ====='\n"
        + "".join(chunks)
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_text(body, encoding="utf-8")
    os.replace(tmp, out)
    if args.json:
        print(json.dumps({"files": len(names), "bytes": out.stat().st_size,
                          "skipped": skipped, "redacted": redacted}, ensure_ascii=False))
    else:
        print(f"бандл: {out} | файлов: {len(names)} | {out.stat().st_size // 1024} КБ")
        for s in skipped:
            print(f"  пропущен: {s}")
        for s in redacted:
            print(f"  отредактировано: {s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
