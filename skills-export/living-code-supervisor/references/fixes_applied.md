# Fixes Applied to Living Code Ecosystem

## 1. Wrapper Script Quoting Issues
- **Problem**: Scripts like `wrapper_auditor.sh` and `wrapper_producer.sh` had incorrect escaping of quotes in the PROMPT variable, leading to `unexpected EOF while looking for matching "'` errors.
- **Fix**: Rewrote the PROMPT assignment using a heredoc (cat <<'EOF' ... EOF) or single quotes to avoid escaping issues.
- **Files**:
  - `/home/thomas/.hermes/scripts/wrappers/wrapper_auditor.sh`
  - `/home/thomas/.hermes/scripts/wrappers/wrapper_producer.sh`

## 2. Model Preference in living_code_agent_wrapper.py
- **Problem**: The fallback chain in `living_code_agent_wrapper.py` did not prioritize the working model `nvidia/nemotron-3-super-120b-a12b`, causing fallback to non-working models and HTTP 404 errors.
- **Fix**: Updated the `fallback_chain` list to put `('nvidia/nemotron-3-super-120b-a12b', 'nvidia')` as the first element.
- **File**: `/home/thomas/.hermes/scripts/living_code_agent_wrapper.py`

## 3. Report Generation in Russian Language
- **Problem**: The `living-code-supervisor.py` script's `generate_report` function was producing English report text.
- **Fix**: Rewrote the `generate_report` function to output all text in Russian, including section headers and table headers.
- **File**: `/home/thomas/.hermes/scripts/living-code-supervisor.py`

## 4. Report Delivery as File Attachments
- **Problem**: Some scripts were sending plain text messages instead of file attachments, violating the policy of no text messages for reports.
- **Fix**: Ensured all report sending uses `hermes send --to telegram "MEDIA:/absolute/path/to/report.md"` and never plain text.
- **Files**:
  - `/home/thomas/.hermes/scripts/monitor_llm_keys.sh`
  - `/home/thomas/.hermes/scripts/living-code-supervisor.py`
  - Other specialized scripts (professor_sync, auditor, producer wrappers) that call the reporting logic.

## 5. Cron Job Model Configuration
- **Problem**: Several cron jobs were configured with non-working or outdated models, causing HTTP 404 errors or drift_skip.
- **Fix**: Updated all relevant cron jobs to use `--model nvidia/nemotron-3-super-120b-a12b --provider nvidia` via `hermes cron edit`.
- **Jobs**:
  - LV-coder-superguard (9773866ed22c)
  - LV-coder-elemental-life (f9365e6513e5)
  - LV-coder-elemental-life-2 (2e4da3acd07b)
  - LV-coder-cybertarot (ecc3105fe44d)
  - LV-producer (3afe931bdf6c)
  - LV-professor (3e18b5951ee5)
  - LV-inquisitor (e9cecea7874b)
  - LV-searcher (da6991877b14)
  - LV-supervisor (e169a2b3db99)
  - LV-auditor (bf9ae9bb523d)
  - LV-lord-of-code (12aa48017088)

## Verification
After applying these fixes, all cron jobs run successfully, reports are generated in Russian and sent as file attachments, and no plain text report messages are sent.

## References
- Living Code Ecosystem documentation: /home/thomas/LivingCode/
- Scripts location: /home/thomas/.hermes/scripts/
- Wrappers location: /home/thomas/.hermes/scripts/wrappers/
- Reports location: /home/thomas/.hermes/reports/