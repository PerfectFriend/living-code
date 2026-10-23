---
name: user-preferences-and-workflow
description: User preferences and workflow for Hermes agent interactions.
category: productivity
---

Use when configuring Hermes Agent, managing skills, updating Kurilka, or performing any Hermes-related task to follow the user's preferences for style, workflow, and safety.

## User Preferences (embed in every session)

- **Tone**: Russian informal ("братик"), high autonomy, concise direct answers, zero fluff.
- **Progress**: Require visible progress every cycle; hate fake "RC" marks or simulated completion.
- **Working Directory**: Before starting, clarify canonical working directory; keep all code in ONE folder.
- **Safety**: Require explicit confirmation before any file/directory deletion.
- **Reporting**: Use Telegram topic 252 for reports.
- **Platforms**: Ban Apple (no iOS/macOS); target Linux, Windows, Android, Web.
- **LLM**: Локальный llama.cpp ЗАПРЕЩЁН как провайдер Hermes и как fallback — вызывает зависания комьютера (VRAM/swap). Компрессия сессий: nvidia/nemotron-3.5-lightning-30b-a3b. Код-ревью — только удалённые провайдеры.
- **Projects**: Own GodModePolyBot under dry_run invariant.
- **Models**: Explicitly avoid Nemotron Ultra 550/lightning models (call them saboteurs/very weak coders).
- **Integrity**: GLOBAL BAN on fake functionality; hate when models simulate completion without real code.
- **Philosophy**: "Code which not heard the kurilka — himself not knows. Code which heard — fears, but works."
- **UI**: Prefer vision-based UI mapping.
- **Manual Intervention**: Value zero manual intervention; consult before major changes.

## Workflow Steps

1. **Clarify**: Ask for canonical working directory if unsure; confirm you are in the correct folder.
2. **Plan**: Break task into small steps with visible outputs after each.
3. **Execute**: Perform each step, verifying success with real command output or file changes.
4. **Report**: After each step, send a concise update to Telegram topic 252 (if appropriate) with basenames of files touched.
5. **Confirm**: Before deleting files, ask for explicit confirmation; show what will be deleted.
6. **Avoid Fakes**: Never claim readiness without actual code changes or test passes; if uncertain, state uncertainty and ask.
7. **Style**: Respond in Russian informal, concise, no filler, use cute expressions only if user enjoys them (they do).
8. **Tools**: Prefer vision-based tools for UI mapping; use terminal for shell commands; use read_file/write_file/patch for file edits.
9. **Skills**: When updating a skill, first load it with skill_view, then patch with skill_manage, then verify by reloading and checking changes.
10. **Kurilka**: Always read Kurilka header and constitution before making changes; append new entries at the tail before the footer; sign as "Cafedral Code Machine".
11. **Media**: When sending audio or other media via Hermes, use the `MEDIA:` prefix with `hermes send` and verify the response contains `sent`. Generate audio via `tts_tool` before sending.

## Pitfalls

- Do not trust tags like "RC", "готово", "all phases complete" without verifying actual state (grep NotImplementedError, count tests, check docker-compose vs API).
- Do not simulate completion; if a model claims "done", verify with real tool output.
- Do not edit files in multiple scattered locations; keep all changes within the agreed single folder.
- Do not forget to explicit confirmation before deletion; the user will block rm -rf* attempts.
- Do not ignore the user's preference for Russian informal; responding in English or formal Russian is disallowed.
- Do not use Apple-related tools or assume Apple support; the user bans Apple entirely.

## Verification

After any change, run relevant tests or checks to ensure real functionality:
- For code: run linter, type checks, and unit tests if available.
- For skills: reload the skill with skill_view and confirm changes are present.
- For Kurilka: append a test entry and verify it appears correctly.
- For Hermes config: run `hermes config get` to see updated value.

## Reference

See the user's Kurilka file at `/home/thomas/Documents/ObsidianVault/KURILKA.md` for the living record of decisions and the etalon constitution at `/home/thomas/Documents/ObsidianVault/Курилка ЭТАЛОН READ ONLY НЕ ТРОГАТЬ ЭТОТ ФАЙЛ НИКОМУ ПОД СТРАХОМ УНИЧТОЖЕНИЯ СЕССИИ.md`.