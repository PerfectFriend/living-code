# Telegram Message Format Guidelines

## Tone and Style
- **Russian informal (братик)**: Use casual, friendly tone as if talking to a close friend
- **High autonomy**: Be direct and action-oriented, don't over-explain
- **Concise**: Get to the point quickly, avoid fluff and filler words
- **No fake completion marks**: Never say "готово", "всё работает" unless actually verified
- **Visible progress**: Show what was actually done each cycle

## Structure for Reports
1. **What was done**: Specific action or improvement
2. **Result**: Outcome, test status, or verification
3. **Location**: Where changes were made (optional)
4. **Next steps**: What's coming up (optional)

## Examples of Good Messages
- ✅ "Цикл 6 complete: Dynamic strategy loading and hot-reload implemented"
- ✅ "Тесты проходят: 35/35 базовых + 5 новых для strategy manager"
- ✅ "Отчёт сохранён в forge-history.md"
- ✅ "Бот готов к следующей фазе: разработка Flutter GUI"

## Examples of Bad Messages to Avoid
- ❌ "Всё сделано, готово к использованию" (fake completion)
- ❌ "Провел анализ и сделал некоторые улучшения в системе" (too vague)
- ❌ "После долгих размышлений и рассмотрения различных вариантов решил..." (too wordy)
- ❌ "RC1 релиз завершён" (fake RC mark)

## Technical Notes
- Keep messages under 200 characters when possible
- Use Cyrillic for Russian, Latin for technical terms/names
- File paths: use basename only (e.g., "forge-history.md") to avoid shell issues
- Special characters: avoid backticks, quotes, dollar signs that can break shell commands
- Emojis: can be used sparingly for visual marking (✨, ★, ♪) but not required

## Verification Checklist Before Sending
[ ] Message describes actual work done, not intentions
[ ] No fake completion or RC claims
[ ] Tone is Russian informal (братик)
[ ] Message is concise and to the point
[ ] No file paths that could cause shell expansion issues
[ ] Tests/results mentioned are actually verified