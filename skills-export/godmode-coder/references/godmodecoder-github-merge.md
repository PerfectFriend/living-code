# GodModeCoder GitHub Merge Workflow — Reference (2026-08-22)

## Task: Consolidate GodModeCoder-backup into Main Repo

### Background
- Main repo: `PerfectFriend/GodModeCoder` (flash drive at `/run/media/thomas/F2DB-14E5/backup/projects/GodModeCoder`)
- Backup repo: `PerfectFriend/GodModeCoder-backup` (had additional content: updated graph.yaml v3.0, Evolution folder, textbook_learn.py)
- Goal: Merge best of both, push to GitHub, delete backup repo

### Steps Performed

1. **Clone backup repo** to inspect:
```bash
cd /tmp
git clone https://github.com/PerfectFriend/GodModeCoder-backup.git
```

2. **Compare content** - backup had:
   - Updated `configs/graph.yaml` (v3.0, 13 nodes, 20 edges)
   - `Evolution/` folder with 13 node files
   - `scripts/textbook_learn.py` (NVIDIA Nemotron deep study cron)
   - Updated `godmode-coder` skill with auto-study

3. **Merge to flash drive**:
```bash
cd /run/media/thomas/F2DB-14E5/backup/projects/GodModeCoder
# Copy skill
mkdir -p .hermes/skills/autonomous-ai-agents/godmode-coder/references
cp -r /home/thomas/.hermes/skills/autonomous-ai-agents/godmode-coder/* .hermes/skills/autonomous-ai-agents/godmode-coder/

# Copy textbook_learn.py
cp /tmp/GodModeCoder-backup/scripts/textbook_learn.py scripts/

# Commit and push
git add -A
git commit -m "📚 Add godmode-coder skill with auto-study of Учебник and Vault + textbook_learn.py cron script"
git push origin master
```

4. **Verify on GitHub** - READMEs (EN/RU/ES with banners) + skill + scripts all present

5. **Delete backup repo** (requires `delete_repo` scope):
```bash
gh auth refresh -h github.com -s delete_repo
gh repo delete PerfectFriend/GodModeCoder-backup --yes
```

### Key Learnings

- **Flash drive = intermediate remote** — always push to both flash and GitHub
- **Skill auto-load** — configured via Hermes profile `auto_load_skills`
- **README trilingual** — EN/RU/ES with header/footer banner images in `assets/`
- **Cron script** — `textbook_learn.py` runs every 30min via NVIDIA Nemotron API
- **Backup repo cleanup** — prevents confusion, single source of truth

### Files Added/Updated in This Merge
| File | Description |
|------|-------------|
| `.hermes/skills/autonomous-ai-agents/godmode-coder/SKILL.md` | Updated with auto-study of Учебник + Vault |
| `.hermes/skills/autonomous-ai-agents/godmode-coder/references/GODMODE_README.md` | Reference doc |
| `scripts/textbook_learn.py` | NVIDIA Nemotron deep study cron |
| `README.md` / `README.ru.md` / `README.es.md` | Trilingual with banners |