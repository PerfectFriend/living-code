# GodModePolyBot Strategy Development Workflow

## Summary
This document captures the workflow for developing and stabilizing trading strategies in GodModePolyBot, based on work done with BTCMicrostructureStrategy.

## Key Steps

### 1. Add Signal Validation Method
Every strategy should have a `validate_signal` method:
```python
def validate_signal(self, signal: Signal) -> bool:
    """Additional validation before signal execution."""
    # Basic field validation
    if not signal.token_id or not signal.market_slug:
        return False
    
    # Probability range validation
    if signal.predicted_prob <= 0 or signal.predicted_prob >= 1:
        return False
    
    # Confidence validation
    if signal.confidence < 0.1 or signal.confidence > 1.0:
        return False
    
    # Strategy-specific validation here
    
    return True
```

### 2. Fix __init__ for None Config
Handle case where config is None:
```python
def __init__(self, config: dict[str, Any] | None = None):
    super().__init__(config)
    if config is None:
        config = {}
    # Safe config access
    self.scan_interval = config.get("scan_interval_sec", 60)
```

### 3. Enable Strategy in Config
In `config.yaml`:
- Set `enabled: true` for the strategy
- Add strategy name to `enabled` list

### 4. Run All Components
Start in dry-run mode:
- API: `.venv/bin/python -m src.cli.main api --port 3888`
- Dashboard: `npm run dev` in web/
- Telegram: `.venv/bin/python -m src.cli.main telegram`

### 5. Maintain dry_run:true Invariant
Never disable dry_run without explicit owner approval.

### 6. Update Kurilka
Add progress reports to `/home/thomas/Documents/ObsidianVault/KURILKA.md`:
- New entries go TOP after header and charter
- Format: `## [Дата-Время] Имя-Отчество\nСообщение\n[+Z]/[?X]/[!!]`

### 7. Run Tests Regularly
```bash
.venv/bin/python -m pytest
```

## Pitfalls to Avoid
- Missing validate_signal method
- Not handling None config in __init__
- Forgetting to enable strategy in config
- Violating dry_run invariant
- Starting components on occupied ports
- Not updating Kurilka

## Verification
After applying workflow:
1. Strategy instantiates without errors
2. validate_signal filters invalid signals
3. Strategy enabled in config.yaml
4. All components start and show readiness
5. All tests pass
6. Kurilka updated correctly
7. dry_run: true maintained

This workflow ensures strategy is ready for integration testing and dry-run use.