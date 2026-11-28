#!/usr/bin/env python3
"""Показать точный вид строковых литералов рядом с маркером.

Нужен, когда набранная вручную строка не совпадает с файлом: вывод инструментов
усекает длинные значения, а в исходнике встречаются невидимые символы (U+00A0).

Использование:
    python3 scripts/inspect_literals.py <file> <marker> [--max 10]
"""
import hashlib
import pathlib
import re
import sys

LITERAL = re.compile(r'"([^"\\]*(?:\\.[^"\\]*)*)"')


def main() -> None:
    if len(sys.argv) < 3:
        raise SystemExit("usage: inspect_literals.py <file> <marker> [--max N]")
    file_path = pathlib.Path(sys.argv[1])
    marker = sys.argv[2]
    limit = 10
    if "--max" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--max") + 1])

    lines = file_path.read_text(encoding="utf-8").split("\n")
    shown = 0
    for number, line in enumerate(lines, start=1):
        if marker not in line:
            continue
        shown += 1
        if shown > limit:
            print("...")
            break
        print(f"--- {file_path}:{number}")
        print(f"line: {line!r}")
        for literal in LITERAL.findall(line):
            digest = hashlib.sha256(literal.encode("utf-8")).hexdigest()[:12]
            flags = []
            if any(ord(char) > 127 for char in literal):
                flags.append("non-ASCII")
            if "\u00a0" in literal:
                flags.append("NBSP")
            print(f"  literal len={len(literal)} sha256[:12]={digest} {' '.join(flags)}")
            print(f"  repr: {literal!r}")
    if shown == 0:
        print(f"маркер {marker!r} не найден в {file_path}")


if __name__ == "__main__":
    main()
