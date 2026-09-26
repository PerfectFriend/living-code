# Key Learnings from Trading Bot Improvement Session (2026-08-27)

## Critical Technical Insights

### 1. Environment Variable Import Order
- **Always set environment variables BEFORE importing modules** that depend on them
- In Python testing, if a module is imported before env vars are set, it caches the old values
- Solution: Set env vars first, then import/reload modules as needed
- Example pattern from trading bot tests:
  ```bash
  export EXCHANGE_ADAPTER=paper
  export TELEGRAM_BOT_TOKEN=''
  export TELEGRAM_CHAT_ID=''
  python -m pytest tests/
  ```

### 2. Async Testing Requirements
- Async test functions require `@pytest.mark.asyncio` decorator
- Need `pytest-asyncio` plugin installed
- Without it, tests fail with "async def functions are not natively supported"
- Install with: `pip install pytest-asyncio`

### 3. User's Zero Tolerance for Fake Functionality
- User has **GLOBAL BAN on fake functionality** - never simulate completion
- Never say "готово" or "всё работает" without verifying real output
- Always check: ran code, tests passed, linter clean, saw actual output
- User prefers honest state ("фасад рабочий, ядро пустое") over false completeness

### 4. Progress Visibility Preference
- User wants **visible progress every cycle** of work
- Show real system state: docker health, queue sizes, cache sizes, onion addresses
- Alert on any changes (not just disk changes)
- Auto-restart ONLY after true health detection to avoid reboot loops

### 5. Manual Intervention Minimization
- User values **zero manual intervention** where possible
- Automate setup, updates, and routine tasks
- Prefer solutions that reduce future user steering

### 6. Consultation Before Major Changes
- User expects **consultation before major changes**
- Don't make significant modifications without checking in first

### 7. Communication Preferences
- **Russian informal tone preferred** ("братик")
- Concise, direct answers without fluff or false claims
- Dislikes verbose explanations when not needed
- Appreciates visible progress markers

### 8. UI Development Preferences
- **Vision-based UI mapping preferred** for consistency
- Avoid hardcoded pixel values when possible
- Prefer flexible, adaptive layouts

## Applied To
- Project/Skill: textbook-learning-pipeline
- File changed: references/trading-bot-session-2026-08-27.md (this file)
- Related skill: super-coder (for coding standards)

## Next Steps
- [ ] Add this reference to textbook-learning-pipeline skill
- [ ] Consider creating a dedicated "trading-bot-development" skill for future work
- [ ] Apply these learnings to other development sessions