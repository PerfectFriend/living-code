"""
Dead-code finder via AST import-graph reachability.

Use when auditing AI-generated code for unused/imitation packages before
deleting them. A naive `grep -r "import X"` misses:
  (1) RELATIVE imports (`from ..config import get_config`) — grep for
      `src.config` finds nothing, so the package looks dead but isn't.
  (2) DEEP chains: A imports B imports C; deleting C because "no direct
      importer" breaks B at runtime (ModuleNotFoundError).

This script builds the real reachability graph from entry points and reports
packages with NO path from any root. Re-verify each "dead" candidate with the
secondary grep below before deleting.

Run:  python references/ast_deadcode_graph.py <src_dir> [root1 root2 ...]
"""
import ast, os, glob, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "src"
roots = sys.argv[2:] or ["cli", "api", "backtest", "alerts", "telegram_bot",
                          "core", "engine", "execution", "clients", "strategies"]

# module path (dots) -> file
modules = {}
for path in glob.glob(f"{ROOT}/**/*.py", recursive=True):
    rel = os.path.relpath(path, ROOT)[:-3].replace("/", ".")
    if rel.endswith(".__init__"):
        rel = rel[: -len(".__init__")]
    modules[rel] = path

def imports_of(path):
    out = []
    try:
        tree = ast.parse(open(path, encoding="utf-8").read())
    except Exception:
        return out
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("src."):
            out.append(n.module[len("src."):])
        elif isinstance(n, ast.Import):
            for a in n.names:
                if a.name.startswith("src."):
                    out.append(a.name[len("src."):])
    return out

graph = {m: imports_of(p) for m, p in modules.items()}

reachable = set()
for r in roots:
    if r in modules:
        reachable.add(r)
    for m in modules:
        if m == r or m.startswith(r + "."):
            reachable.add(m)

changed = True
while changed:
    changed = False
    for m in list(reachable):
        for dep in graph.get(m, []):
            for cand in (dep, *[d for d in modules if d == dep or d.startswith(dep + ".")]):
                if cand in modules and cand not in reachable:
                    reachable.add(cand)
                    changed = True

all_top = sorted({m.split(".")[0] for m in modules if m.split(".")[0]})
top_alive = {t for t in all_top if any(m == t or m.startswith(t + ".") for m in reachable)}
dead = [t for t in all_top if t not in top_alive]

print("ALIVE:", top_alive)
print("CANDIDATE-DEAD:", dead)

# SECONDARY CHECK: do any ALIVE files reference a dead pkg (absolute OR relative)?
import re
alive_files = [p for p in glob.glob(f"{ROOT}/**/*.py", recursive=True)
               if os.path.relpath(p, ROOT)[:-3].replace("/", ".").split(".")[0] in top_alive]
truly_dead = []
for c in dead:
    pats = [re.compile(rf"\bfrom\s+src\.{c}(\.|\b)"), re.compile(rf"\bimport\s+src\.{c}(\.|\b)"),
            re.compile(rf"\bfrom\s+\.{1,2}{c}(\.|\b)"), re.compile(rf"\bimport\s+{c}(\.|\b)")]
    used = False
    for f in alive_files:
        txt = open(f, encoding="utf-8").read()
        if any(p.search(txt) for p in pats):
            used = True
            break
    if not used:
        truly_dead.append(c)

print("TRULY-DEAD (safe to delete):", truly_dead)
