# Agent-knowledge layers — extended audit

Greps and removal recipes per layer. Adapt `<subsystem>` and its generic terms.

## Finding the concept, not just the name

Search the binary name, the service name, and the CONCEPT words, because prose layers
refer to the concept:

```bash
grep -rniE 'llama-?cpp|llamacpp|local[ -]?(llm|inference|model)|GGUF|ollama' \
  ~/.hermes/skills ~/.hermes/cron/jobs.json ~/.hermes/config.yaml
```

Add the project's own vocabulary: "fallback provider", "code review model", "compressor".

## Reading a hit before acting

Three classes of hit, only one of which needs action:

1. **Directive** — "run Hermes with X", "keep X locally", a launch command, a provider YAML
   block. Rewrite or delete.
2. **Diagnostic statement** — "there is no `provider: llamacpp` shortcut", "X is not
   configured". Keep; it is false-positive bait for every future audit.
3. **Your own ban sentence.** Also a false positive. Exclude by phrasing, e.g.
   `grep -v 'do not\|never\|banned'`.

## Per-layer recipes

**Skills.** Enumerate the whole tree; skills are many small dirs and easy to under-count:
```bash
grep -rlniE '<subsystem>' ~/.hermes/skills --include=SKILL.md --include='*.md'
```
A skill whose *name* is the subsystem teaches nothing else — remove the directory. A
skill that merely mentions it needs its sentence rewritten.

**Memories.** Prose files; grep concept words. Rewrite the line to a prohibition with the
reason, rather than deleting context that may still be true.

**Cron.** Parse the registry and flag any job whose command, script, or prompt names the
subsystem:
```bash
python3 -c "import json;d=json.load(open('$HOME/.hermes/cron/jobs.json'));\
[print(j.get('id'),j.get('name')) for j in d.get('jobs',d if isinstance(d,list) else []) \
if '<subsystem>'.lower() in json.dumps(j).lower()]"
```
Disable rather than delete when unsure — reversible, and the registry is the only store.

**Units.** Both levels:
```bash
systemctl --user list-unit-files | grep -i '<subsystem>'
ls -l ~/.config/systemd/user/ /etc/systemd/system/ | grep -i '<subsystem>'
```
`disabled` ≠ safe (dependency targets can still pull it in); `-> /dev/null` is masked and
is the end state. Then `systemctl --user daemon-reload`.

## Closing the report

Report shape that the user can act on:

| Layer | Remaining |
|---|---|
| config.yaml | 0 |
| memories | 0 |
| cron registry | 0 |
| autostart | masked |
| skill directives | 0 |

Plus: deleted skill/file counts, backup path, sudo-pending items, and spared items with
their justification.
