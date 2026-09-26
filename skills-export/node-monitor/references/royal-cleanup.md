# Monitor Cleanup: Remove Royal/Iste Legacy Code

## Problem
The node-monitor.py contained references to Kingdom/royal/Iste legacy code that was
either dead (referring to non-existent services) or should be removed for a clean
production build. These included:
- `px-node-royal-bot.service` systemd unit
- `royal.enabled` Docker marker
- `liberty-voice-en` / `Liberty Voice` radio station IDs
- `Royal Services Bot` docker section
- `stmaria.org` links

## How to Clean

### 1. Delete the dead systemd unit
```bash
rm -f /home/thomas/ParanoidX/systemd/px-node-royal-bot.service
```

### 2. Clean install-services.sh / uninstall-services.sh / deploy.sh / backup.sh
Remove any lines referencing `royal` (case-insensitive). The scripts were edited
automatically by the agent (see git commit history).

### 3. Go code: radio stations + acestep music prompts
In `internal/radio/radio.go` and `internal/radio/radio_test.go`:
- `Liberty Voice` → `PX Voice`
- Music prompt texts referencing "island" / "radio island" → neutral prompts

In `internal/radio/acestep/client.go` and `acestep/doc.go`:
- Remove "radio island" / "island music" comments

### 4. Docker: royal.enabled marker
In `docker/startup.sh`:
- Remove the `royal.enabled` block (≈6 lines starting at line 94)
- Rename "Royal Services Bot" comment to "Services Bot" (lines 567-573)

### 5. Dashboard guide + branding
- `docs/USER-GUIDE-RU.md`: replace "Royal ParanoidX Transport Node" → "ParanoidX Transport Node"
- `internal/radio/acestep/doc.go`: `// island music` → `// background music`
- `~/.local/share/ParanoidX/royal.enabled` — delete the file if present

### 6. Monitor branding
In `~/bin/node-monitor.py`:
- `Royal ParanoidX Transport Node` → `ParanoidX Transport Node` (window title + hdr markup)
- `"Isle/Royal клиенты (REST API)"` → `"Мобильные/десктоп клиенты (REST API)"`

## Verification
After cleanup:
  - `grep -rn -iE "royal|liberty|stmaria|kingdom" --include="*.go" --include="*.py" --include="*.sh" . 2>/dev/null | grep -v bip39 | grep -v ".git" | wc -l` → should be 0 (excluding wordlist)
  - `go build ./... && go test ./...` → all ok
  - `git diff --stat` shows only the intended removals/additions

## Related
- The monitor's `_on_qr_clicked()` and Network-tab QR code feature was added during the
  same session; both cleanups are independent but complementary.
- The `install.sh` script should be updated to *also* perform these cleanups on first run,
  so new deployments don't carry the legacy code forward.