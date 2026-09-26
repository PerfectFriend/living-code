---
name: flash-drive-backup
description: "Daily 03:00 cron backs up new skills to flash drive Git."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [backup, cron, flash-drive, git, skills]
    related_skills: [godmode-coder, cron-scripts-linux-migration]
---

## When to Use
- Daily automated backup of newly created/modified Hermes skills to flash drive
- Manual trigger when you've created new skills today and want immediate backup
- Part of the redundancy strategy: flash (intermediate) + GitHub (canonical)

# Flash Drive Skills Backup — Daily Cron Job

## Overview
Daily cron job that backs up newly created/modified Hermes skills to the flash drive bare Git repo (`HermesSkills.git`). Runs at 03:00 every night.

## Script
**Location:** `/home/thomas/.hermes/scripts/backup-skills-to-flash.py`

**What it does:**
1. Scans target skill categories for directories modified today
2. Copies them to `/tmp/hermes-skills-daily-backup/`
3. Initializes git, adds flash remote, commits, and force-pushes to flash drive

## Target Categories
- autonomous-ai-agents
- devops
- creative
- productivity
- mlops
- mlops-inference
- software-development
- research
- note-taking
- media
- email
- smart-home
- social-media

## Cron Job
**Job ID:** `6540b0386319`
**Schedule:** `0 3 * * *` (daily at 03:00)
**Delivery:** `local` (no agent, silent unless error)

## Flash Drive Repo
**Path:** `/run/media/thomas/035572a3-dd39-4883-83f3-7f9a61d6820f/git/HermesSkills.git`
**Type:** Bare Git repository (created with `git init --bare`)

## Manual Run
```bash
/home/thomas/.hermes/hermes-agent/venv/bin/python /home/thomas/.hermes/scripts/backup-skills-to-flash.py
```

## Notes
- Flash drive is 7GB — when full, upgrade to 32GB
- Always push to BOTH flash AND GitHub (redundancy)
- Flash = intermediate backup (survives HDD failure)
- GitHub = permanent canonical source
- Script only backs up top-level category directories modified today (not recursive subdirs)