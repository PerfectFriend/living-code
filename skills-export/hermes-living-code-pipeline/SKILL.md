---
name: hermes-living-code-pipeline
description: Manages Living Code pipeline with fallbacks and voice.
---

# Hermes Living Code Pipeline Skill

Manages the Living Code Protocol pipeline with automatic fallback models, voice configuration, and agent triggering.

## When to Use

Use when you need to:
- Configure cron jobs for Living Code agents (coder, auditor, lord, producer) with fallback model chains
- Set up automatic triggering between agents without timeout delays
- Configure Russian male voice for TTS output
- Ensure pipeline continuity despite model provider failures

## Setup Steps

1. **Configure TTS for Russian male voice**
   ```bash
   hermes config set tts.provider piper
   hermes config set tts.piper.voice ru_RU-ruslan-medium
   ```

2. **Install required TTS engine**
   ```bash
   pip install piper-tts
   python3 -m piper.download_voices ru_RU-ruslan-medium
   ```

3. **Set default model for fallback chain**
   ```bash
   hermes config set model.default nvidia/nemotron-3-super-120b-a3b
   ```

4. **Create wrapper scripts** (see references/living_code_wrapper_template.sh)
   - Place in `~/.hermes/scripts/wrappers/`
   - Each wrapper handles:
     - Model fallback chain (Super → Ultra → Ollama → Lemonade)
     - Agent triggering via cron job IDs
     - Journal reading for project determination (Producer)

5. **Configure cron jobs with wrappers**
   Example for SuperGuard coder:
   ```bash
   hermes cron edit <job_id> \
     --script wrappers/wrapper_superguard.sh \
     --model nvidia/nemotron-3-super-120b-a3b \
     --provider nvidia \
     --no-agent
   ```

   Repeat for other agents with appropriate wrapper scripts and model/provider.

6. **Verify pipeline**
   - Check journal for trigger entries: `[TRIGGER_AUDITOR]`, `[TRIGGER_LORD]`, `[TRIGGER_PRODUCER]`
   - Ensure reports are generated and sent via Telegram
   - Monitor cron execution for seamless transitions

## Pitfalls & Troubleshooting

- **Voice not changing**: Ensure `piper` provider is selected and voice package downloaded.
- **Model fallback not triggering**: Check that wrapper script includes fallback chain and error handling.
- **Cron job fails with "no model configured"**: Verify both `model` and `provider` fields are set on the cron job (not relying solely on config default).
- **Agent not triggering next**: Confirm wrapper script calls `hermes cron run <next_job_id>` on success.
- **Journal parsing fails**: Wrapper uses `grep -o '\[TRIGGER_LORD\] [a-zA-Z0-9-]*'` – ensure journal format matches.

## References

- `references/living_code_wrapper_template.sh` – Base wrapper script for agents
- `references/model_fallback_chain.yaml` – Ordered fallback model/provider list
- `references/cron_job_ids.md` – Mapping of agent names to cron job IDs

## Related Skills

- `hermes-agent` – Core agent configuration
- `hermes-cronjob` – Managing scheduled tasks
- `hermes-tts` – Text-to-speech configuration