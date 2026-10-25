#!/usr/bin/env python3
"""Нормализация блока импортов Kotlin под detekt/ktlint.

- сортирует импорты по layout: *, java.**, javax.**, kotlin.**, ^ (алиасы последние)
- удаляет пустые строки внутри блока импортов (ImportOrdering их не терпит)
- оставляет ровно одну пустую строку между `package` и блоком импортов
- проверяет отсутствие дублей импортов

Использование:
    python3 scripts/normalize_imports.py path/to/Foo.kt [path/to/Bar.kt ...]
"""
import pathlib
import re
import sys


def group(path: str) -> int:
    if re.search(r"\bas\s", path):
        return 4
    if path.startswith("java."):
        return 1
    if path.startswith("javax."):
        return 2
    if path.startswith("kotlin."):
        return 3
    return 0


def normalize(file_path: str) -> None:
    path = pathlib.Path(file_path)
    lines = path.read_text(encoding="utf-8").split("\n")
    import_lines = [i for i, line in enumerate(lines) if line.startswith("import ")]
    if not import_lines:
        print(f"{file_path}: импортов нет — пропущен")
        return
    first, last = import_lines[0], import_lines[-1]
    block = [lines[i] for i in import_lines]
    paths = [line[len("import "):] for line in block]
    duplicates = sorted({p for p in paths if paths.count(p) > 1})
    if duplicates:
        raise SystemExit(f"{file_path}: дубли импортов: {duplicates}")
    order = sorted(range(len(paths)), key=lambda i: (group(paths[i]), paths[i]))
    sorted_block = [block[i] for i in order]
    head = lines[:first]
    while head and head[-1].strip() == "":
        head.pop()
    head.append("")
    path.write_text("\n".join(head + sorted_block + lines[last + 1:]), encoding="utf-8")
    changed = "порядок изменён" if sorted_block != block else "порядок уже верный"
    print(f"{file_path}: импортов {len(block)} — {changed}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: normalize_imports.py <file.kt> [file.kt ...]")
    for argument in sys.argv[1:]:
        normalize(argument)
