---
name: clause-second-brain
description: Set up Claude Code second-brain workspace.
category: devops
---

# Claude Second Brain & Folder Workflow

Create a `second-brain` folder, launch Claude Code inside it, install GWS CLI, and add a `memory` folder with `CLAUDE.md` rules. This transforms Claude Code from a one-off tool into a persistent knowledge system that learns across sessions.

## When to Use

User wants a persistent, organized Claude Code workspace that learns and accumulates knowledge across sessions.

## Workflow

1. Create folder `second-brain`
2. Launch Claude Code inside it and install GWS CLI (for Gmail, Calendar, Drive access)
3. Create folder `memory`
4. Create `CLAUDE.md` in root with rule to save important info into `memory`

## Why It Works

Contains all Claude Code interactions within one directory. The `memory` folder stores learned information, patterns, and context. The `CLAUDE.md` file provides persistent instructions and rules. GWS CLI integration enables broader application access (email, calendar, drive).

## Practical Application

Every session builds upon previous learnings stored in the `memory` folder, creating an evolving second brain that gets smarter over time.

## Pitfalls

- Don't place the second-brain folder inside system directories
- Ensure CLAUDE.md rules are specific and don't conflict with Claude's natural behavior
- Regularly review and clean the memory folder to prevent clutter