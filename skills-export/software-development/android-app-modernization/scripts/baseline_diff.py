#!/usr/bin/env python3
"""Prove that a regenerated detekt baseline only shrank.

Usage:
    python3 baseline_diff.py BEFORE.xml AFTER.xml

Exit codes:
    0 - baseline did not grow (removed >= 0, added == 0)
    1 - new violations were baselined (forbidden by the "baseline only shrinks" rule)
    2 - usage or parse error

Baseline IDs are the <ID> elements of the XML; group them by the rule name
(the part before the first colon) to see which rules improved or regressed.
"""
import sys
import xml.etree.ElementTree as ET
from collections import Counter


def ids(path):
    root = ET.parse(path).getroot()
    return Counter((node.text or "").strip() for node in root.iter("ID"))


def by_rule(counter):
    return Counter(key.split(":")[0] for key in counter.elements())


def main(argv):
    if len(argv) != 3:
        sys.stderr.write(__doc__ or "")
        return 2
    try:
        before = ids(argv[1])
        after = ids(argv[2])
    except (ET.ParseError, OSError) as exc:
        sys.stderr.write(f"cannot read baseline: {exc}\n")
        return 2

    removed = before - after
    added = after - before
    print(f"before={sum(before.values())} after={sum(after.values())}")
    print(f"removed={sum(removed.values())} added={sum(added.values())}")
    for rule, count in sorted(by_rule(removed).items()):
        print(f"  removed {rule}: {count}")
    for rule, count in sorted(by_rule(added).items()):
        print(f"  ADDED   {rule}: {count}")
    if added:
        print("FAIL: baseline grew - new violations must be fixed, not baselined")
        return 1
    print("OK: baseline did not grow")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
