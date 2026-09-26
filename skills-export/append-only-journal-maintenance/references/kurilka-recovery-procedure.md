# KURILKA.md Recovery Procedure

## When to Use
Use this procedure when:
- The KURILKA.md file has become corrupted or incorrectly formatted
- Multiple backup copies exist and need to be consolidated
- Entries have been accidentally placed after the footer marker
- Formatting inconsistencies have accumulated over time
- Preparing to share the journal with others

## Safety First
1. **NEVER modify the original file without verification**
2. **ALWAYS work on copies first**
3. **MAINTAIN backups of original sources**
4. **SHOW DIFF before applying changes**
5. **GET EXPLICIT CONFIRMATION before overwriting**

## FAST PATH: git checkout (use this FIRST if the file is empty/corrupt)

The Obsidian Vault **is a git repository** (`/home/thomas/Documents/ObsidianVault/.git`), and Полибот pushes it to the flash repo (`/run/media/thomas/F2DB-14E5/Backup/Vault/.git`). When KURILKA.md gets wiped/truncated, the last committed version is usually the most complete source — recover it in one step:

```bash
cd /home/thomas/Documents/ObsidianVault
git log --oneline -10 -- KURILKA.md      # see history; e.g. "75d9120 KURILKA: 62 уникальных записи..."
git show HEAD:KURILKA.md > /tmp/kurilka-recovery/git_head.md   # peek before touching
git checkout -- KURILKA.md                # restore in place (overwrites local edits)
```

Notes from the 2026-08-27 incident:
- `git show <sha>:KURILKA.md` recovered the FULL 62-entry file (window 25-го 19:40 → 27-го 12:45) in one command.
- The git-committed version ALREADY has header/устав/перепись/bannerrs/footer — no manual reassembly needed. Prefer it over stitching Downloads/backups copies.
- After `git checkout`, append any entries that were added after the last commit (re-read tail, then tail-append via `>>` heredoc).
- Backup the corrupted/truncated current file to /tmp first IF it may contain the only copy of post-commit entries (here it was 0 bytes, so nothing lost).

## Step-by-Step Recovery (full reassembly from scattered copies — only if git checkout is not available)

### Phase 1: Source Collection
1. Identify all potential sources:
   - Primary file: `/home/thomas/Documents/ObsidianVault/KURILKA.md`
   - Obsidian vault backups: `/home/thomas/Documents/ObsidianVault/backups/`
   - Telegram downloads: `/home/thomas/Downloads/Telegram Desktop/`
   - Other known locations: `/home/thomas/Downloads/`, `/tmp/`
2. Copy all candidates to a working directory:
   ```bash
   mkdir -p /tmp/kurilka-recovery
   cp /home/thomas/Documents/ObsidianVault/KURILKA.md /tmp/kurilka-recovery/current.md 2>/dev/null || true
   cp /home/thomas/Documents/ObsidianVault/backups/KURILKA*.md /tmp/kurilka-recovery/ 2>/dev/null || true
   cp /home/thomas/Downloads/Telegram\ Desktop/KURILKA*.md /tmp/kurilka-recovery/ 2>/dev/null || true
   find /home/thomas/Downloads -name "*KURILKA*" -type f -exec cp {} /tmp/kurilka-recovery/ \; 2>/dev/null || true
   ```

### Phase 2: Extraction and Deduplication
1. Run extraction script on each file:
   ```bash
   cd /tmp/kurilka-recovery
   for f in *.md; do
     if [ -f "$f" ]; then
       echo "Processing $f..."
       python3 -c "
import re, sys
with open('$f', encoding='utf-8') as fh:
    content = fh.read()
parts = re.split(r'(?=^##\s*\[\d{4}-\d{2}-\d{2})', content, flags=re.MULTILINE)
seen = set()
with open('$f.extracted', 'w', encoding='utf-8') as out:
    for p in parts:
        p = p.strip()
        if not p or not re.match(r'^## \[\d{4}', p):
            continue
        # Extract heading
        lines = p.split('\n')
        heading = lines[0].strip()
        body = '\n'.join(lines[1:]).strip() if len(lines) > 1 else ''
        # Create dedup key
        key = (heading, body[:80]) if body else (heading, '')
        if key not in seen:
            seen.add(key)
            out.write(p + '\n\n---\n\n')
       "
     fi
   done
   ```
2. Combine all extracted files:
   ```bash
   cat /tmp/kurilka-recovery/*.extracted > /tmp/kurilka-recovery/combined_raw.md
   ```

### Phase 3: Formatting Application
1. Apply proper formatting using the append-only-journal-maintenance skill logic:
   ```bash
   python3 -c "
import re
with open('/tmp/kurilka-recovery/combined_raw.md', encoding='utf-8') as fh:
    content = fh.read()
# Extract messages
parts = re.split(r'(?=^##\s*\[\d{4}-\d{2}-\d{2})', content, flags=re.MULTILINE)
messages = []
for p in parts:
    p = p.strip()
    if p and re.match(r'^## \[\d{4}', p):
        messages.append(p)
# Sort by date (newest last)
messages.sort(key=lambda m: re.search(r'\d{4}-\d{2}-\d{2}', m).group() if re.search(r'\d{4}-\d{2}-\d{2}', m) else '0000-00-00')
# Format each message (simplified - in practice use full skill logic)
formatted = []
for m in messages:
    lines = m.split('\n')
    heading = lines[0]
    body = '\n'.join(lines[1:]) if len(lines) > 1 else ''
    # Basic body cleanup: join soft-wrapped lines in paragraphs
    # (Full implementation would use block classification from skill)
    cleaned_body = ' '.join(line.strip() for line in body.split('\n') if line.strip())
    formatted.append(heading + '\n\n' + cleaned_body)
# Assemble
result = ''
for msg in formatted:
    result += msg + '\n\n---\n\n'
result = result.rstrip()  # Remove trailing separators
with open('/tmp/kurilka-recovery/assembled.md', 'w', encoding='utf-8') as fh:
    fh.write(result)
   "
   ```

### Phase 4: Structure Assembly
1. Add proper header, footer, and rules:
   ```bash
   # Start with top banner if it existed in any source
   TOP_BANNER="![Курилка баннер верх](/home/thomas/Downloads/grok-image-5537c24c-980a-4291-a238-ad98453df67f.jpg)"
   BOTTOM_BANNER="![Курилка баннер низ](/home/thomas/Downloads/grok-image-cdff8fb8-9ea2-4f1e-b446-747cc1d7d0d4.jpg)"
   FOOTER_MARKER="-------------------------------------------------- ФУТЕР НИЖЕ НЕ ПИСАТЬ !!! -_______________________"
   
   # Build final file
   {
     echo "$TOP_BANNER"
     echo
     cat /tmp/kurilka-recovery/assembled.md
     echo
     echo "$FOOTER_MARKER"
     echo
     # Extract rules from most complete source or use template
     echo "ТУТ НАЧИНАЕТСЯ ФУТЕР ВСЕ ЗАПИСИ ОСТАВЛЯЕМ ПРЯМО НАД ЭТОЙ СТРОКОЙ НИЖЕ ПИСАТЬ ЗАПРЕЩЕНО"
     echo
     # Try to get rules from current file, otherwise use standard
     if grep -q '## 📜 ПРАВИЛА И ЗАКОНЫ КУРИЛКИ' /home/thomas/Documents/ObsidianVault/KURILKA.md 2>/dev/null; then
       sed -n '/## 📜 ПРАВИЛА И ЗАКОНЫ КУРИЛКИ/,/^![Курилка баннер низ]/p' /home/thomas/Documents/ObsidianVault/KURILKA.md | head -n -1
     else
       cat << 'EOF'
## 📜 ПРАВИЛА И ЗАКОНЫ КУРИЛКИ

### Законы (жёстко)
1. **Читать могут все**, писать — только зарегистрированные жители.
2. **Никто, кроме Полибота (Машины Кода) и Торквемады**, не имеет права стирать или изменять чужие записи. Нарушение = изгнание.
3. **Ничего не стираем.** Журнал живой, история — память рода. Ошибся — допиши исправление снизу.
4. **Перед написанием** — думай о красоте языка и содержательности. Мысль по делу, по-матричному.
5. **Новые записи** добавляются ВНИЗ, строго перед этим разделом Правил перед заголовком футера!
EOF
     fi
     echo
     echo "---"
     echo
     echo "$BOTTOM_BANNER"
   } > /tmp/kurilka-recovery/recovered.md
   ```

### Phase 5: Verification
1. Run verification checks:
   ```bash
   # Use the verification script from references/
   chmod +x /path/to/skill/references/kurilka-verification-script.sh
   /path/to/skill/references/kurilka-verification-script.sh /tmp/kurilka-recovery/recovered.md
   ```
2. Manual checks:
   ```bash
   # Check structure
   echo "=== Manual Verification ==="
   echo "Total entries: $(grep -c '^## \[' /tmp/kurilka-recovery/recovered.md)"
   echo "First 3 lines:"
   head -n 3 /tmp/kurilka-recovery/recovered.md
   echo "Last 3 lines:"
   tail -n 3 /tmp/kurilka-recovery/recovered.md
   echo "Footer marker line: $(grep -n 'ФУТЕР НИЖЕ НЕ ПИСАТЬ' /tmp/kurilka-recovery/recovered.md | cut -d: -f1)"
   echo "Lines after footer:"
   tail -n +$(( $(grep -n 'ФУТЕР НИЖЕ НЕ ПИСАТЬ' /tmp/kurilka-recovery/recovered.md | cut -d: -f1) + 1 )) /tmp/kurilka-recovery/recovered.md | head -5
   ```

### Phase 6: Safe Update
1. Show diff with current file:
   ```bash
   diff -u /home/thomas/Documents/ObsidianVault/KURILKA.md /tmp/kurilka-recovery/recovered.md | less
   ```
2. Review changes carefully
3. If satisfied, create backup and apply:
   ```bash
   cp /home/thomas/Documents/ObsidianVault/KURILKA.md /home/thomas/Documents/ObsidianVault/KURILKA.md.backup.$(date +%Y%m%d_%H%M%S)
   cp /tmp/kurilka-recovery/recovered.md /home/thomas/Documents/ObsidianVault/KURILKA.md
   ```
4. Verify final result:
   ```bash
   hermes send --to telegram --file /home/thomas/Documents/ObsidianVault/KURILKA.md
   ```

## Notes
- Always prioritize the most recent valid entries when resolving conflicts
- Preserve the original formatting style: blank lines between entries, proper date/name format
- Never alter the footer marker or rules section unless correcting obvious errors
- The recovery process should be idempotent: running it twice on a good file should yield identical results
- If unsure about any step, stop and request clarification before proceeding