#!/usr/bin/env python3
"""audit_defects.py — дефект-реестр внешнего аудита Протокола Живого Кода.

Читает машинную сверку (state/external_audit.json) и ведёт реестр подтверждённых
дефектов: новые находки -> открытые дефекты + узлы графа знаний; исчезнувшие из
подтверждённых -> автоматически закрытые (fix verified by re-verify).

Идемпотентен: повторный запуск с тем же отчётом не плодит дубликаты.

Использование:
    python3 audit_defects.py [--state state/external_audit.json] [--kg] [--json]
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path.home() / "LivingCode"
ORC = ROOT / "orchestration"
STATE_DIR = ORC / "state"
VERDICT_FILE = STATE_DIR / "external_audit.json"
DEFECTS_FILE = STATE_DIR / "audit_defects.json"
KG_FILE = ROOT / "knowledge-base" / "knowledge-graph.json"
PRIORITY = {"P0": 90, "P1": 70, "P2": 50}


def log(msg: str) -> None:
    print(f"[audit_defects] {msg}")


def defect_id(f: dict) -> str:
    ref = str(f.get("ref") or "unknown")
    ref = re.sub(r"[^A-Za-z0-9_.-]+", "_", ref)
    claim = re.sub(r"\s+", " ", str(f.get("claim") or ""))[:80]
    digest = re.sub(r"[^A-Za-z0-9]+", "", claim)[:16].lower()
    return f"audit:{ref}:{digest}"


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def update_registry(verdict: dict):
    """Синхронизирует реестр дефектов с подтверждёнными находками."""
    findings = [f for f in verdict.get("findings", []) if f.get("status") == "confirmed"]
    reg = load_json(DEFECTS_FILE, {"defects": []})
    defects = {d["id"]: d for d in reg.get("defects", [])}
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    report = verdict.get("report", "")
    seen = set()
    for f in findings:
        did = defect_id(f)
        seen.add(did)
        ref = str(f.get("ref") or "")
        file_part = ref.split(":")[0]
        line_part = ref.split(":")[1] if ":" in ref else ""
        d = defects.get(did)
        if d is None:
            d = {
                "id": did,
                "severity": f.get("severity") or "P2",
                "ref": ref,
                "file": file_part,
                "line": line_part,
                "claim": str(f.get("claim") or "")[:400],
                "status": "open",
                "first_seen": now,
                "last_seen": now,
                "fixed_at": None,
                "source_report": report,
            }
            defects[did] = d
        else:
            d["last_seen"] = now
            if d.get("status") == "fixed":
                d["status"] = "open"
                d["fixed_at"] = None
            d["claim"] = str(f.get("claim") or d.get("claim", ""))[:400]
    # Закрываем ТОЛЬКО по явному статусу resolved от аудитора.
    # Отсутствие находки != исправление: пустой или неполный аудит не имеет права
    # закрывать дефекты — иначе протокол «лечит» себя отсутствием данных.
    resolved_refs = {str(f.get("ref") or "") for f in verdict.get("findings", [])
                     if f.get("status") == "resolved"}
    closed = 0
    if not findings:
        log("⚠️ аудит не дал ни одной подтверждённой находки — дефекты не трогаю")
    for did, d in defects.items():
        if d.get("status") != "open":
            continue
        if d.get("ref") in resolved_refs:
            d["status"] = "fixed"
            d["fixed_at"] = now
            d.pop("not_seen_in_latest", None)
            closed += 1
        else:
            d["not_seen_in_latest"] = did not in seen
    out = {
        "updated": now,
        "report": report,
        "defects": sorted(
            defects.values(),
            key=lambda x: (PRIORITY.get(x.get("severity"), 10), x.get("ref", "")),
        ),
    }
    save_json(DEFECTS_FILE, out)
    open_in_registry = sum(1 for d in out["defects"] if d.get("status") == "open")
    return out, open_in_registry, closed


def kg_anchor(nodes):
    for n in nodes:
        i = str(n.get("id", ""))
        if "living" in i.lower() and "code" in i.lower():
            return i
    for n in nodes:
        if n.get("type") == "protocol_entity":
            return str(n.get("id"))
    return None


def sync_kg(reg: dict) -> int:
    """Открытые дефекты -> узлы графа; закрытые -> RETIRED с причиной."""
    if not KG_FILE.exists():
        return 0
    kg = load_json(KG_FILE, None)
    if not isinstance(kg, dict) or "nodes" not in kg:
        return 0
    nodes = kg.setdefault("nodes", [])
    edges = kg.setdefault("edges", [])
    anchor = kg_anchor(nodes)
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    by_id = {str(n.get("id")): n for n in nodes}
    added = 0
    for d in reg.get("defects", []):
        nid = d["id"]
        target_status = "DRAFT" if d.get("status") == "open" else "RETIRED"
        node = by_id.get(nid)
        if node is None:
            node = {
                "id": nid,
                "label": f"{d.get('severity')} {d.get('ref')} — {str(d.get('claim',''))[:70]}",
                "type": "security",
                "priority": PRIORITY.get(d.get("severity"), 50),
                "status": target_status,
                "studied": now[:10],
                "file": d.get("file"),
                "props": {
                    "severity": d.get("severity"),
                    "ref": d.get("ref"),
                    "source": "external_audit",
                    "claim": str(d.get("claim", ""))[:300],
                },
                "provenance": {"source": "external_audit", "ts": now},
            }
            if target_status == "RETIRED":
                node["retire_reason"] = "fix verified by re-verify (no longer confirmed)"
            nodes.append(node)
            by_id[nid] = node
            added += 1
        else:
            if node.get("status") != target_status:
                node["status"] = target_status
                if target_status == "RETIRED":
                    node["retire_reason"] = "fix verified by re-verify (no longer confirmed)"
                else:
                    node.pop("retire_reason", None)
            node["props"] = {
                **node.get("props", {}),
                "severity": d.get("severity"),
                "ref": d.get("ref"),
                "claim": str(d.get("claim", ""))[:300],
            }
            node["provenance"] = {"source": "external_audit", "ts": now}
    if anchor:
        have = {(e.get("from"), e.get("to")) for e in edges}
        for d in reg.get("defects", []):
            key = (d["id"], anchor)
            if key in have:
                continue
            edges.append({
                "from": d["id"],
                "to": anchor,
                "link_type": "entity",
                "provenance": {"source": "external_audit", "ts": now},
            })
            have.add(key)
    kg["updated"] = now
    save_json(KG_FILE, kg)
    return added


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default=str(VERDICT_FILE))
    ap.add_argument("--kg", action="store_true", help="синхронизировать узлы графа знаний")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    verdict = load_json(Path(args.state), None)
    if not verdict:
        log("нет машинной сверки аудита — сначала external_audit_gate.py verify")
        return 2
    reg, open_now, closed = update_registry(verdict)
    added = sync_kg(reg) if args.kg else 0
    if args.json:
        print(json.dumps(reg, ensure_ascii=False, indent=2))
    else:
        log(
            f"открытых дефектов: {open_now} | закрыто по факту исправления: {closed}"
            + (f" | новых узлов в графе: {added}" if args.kg else "")
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
