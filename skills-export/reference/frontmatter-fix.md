# Fix for frontmatter library API change in hermes-verify-all.py

## Problem
The `frontmatter` Python library changed its API in v1.3.0. The `Frontmatter` class was removed, and `Frontmatter.read_file()` is no longer available. The test `test_vault_tags()` in `hermes-verify-all.py` was using `from frontmatter import Frontmatter` followed by `Frontmatter.read_file(str(md_file))`, which caused import errors.

## Solution
Use `frontmatter.load()` function instead, which returns a `Post` object. Access tags via `p.metadata.get("tags", [])`.

## Migration Pattern

### Before (v1.x — broken with v1.3.0+):
```python
from frontmatter import Frontmatter
p = Frontmatter.read_file(str(md_file))
tags = set(p.get('attributes', {}).get('tags', []))
```

### After (v1.3.0+):
```python
import frontmatter
p = frontmatter.load(str(md_file))
tags = set(p.metadata.get("tags", []))
```

## Key Differences

| Aspect | Old API (Frontmatter class) | New API (frontmatter.load) |
|--------|---------------------------|---------------------------|
| Import | `from frontmatter import Frontmatter` | `import frontmatter` |
| Loading | `Frontmatter.read_file(path)` | `frontmatter.load(path)` |
| Post object | `Frontmatter` instance | `frontmatter.Post` instance |
| Tags access | `p.get('attributes', {}).get('tags', [])` | `p.metadata.get("tags", [])` |
| Content access | `p.content` | `p.content` |
| Metadata access | `p.attributes` | `p.metadata` |

## Verified Working Files

The following Evolution node files have been confirmed working with the new API:

| File | Tags (via `p.metadata.get("tags", [])`) |
|------|----------------------------------------|
| `superguard.md` | `['#type/pipeline', '#status/alive', '#evolution/graph', '#role/…']` |
| `voice.md` | `['#type/pipeline', '#status/dead', '#evolution/graph', '#role/…']` |
| `evolution_elemental_life.md` | `['#type/project', '#status/alive', '#evolution/graph', '#role/…']` |
| `autonomous_ai_agents.md` | `['#type/skill', '#status/dead', '#evolution/graph', '#role/…']` |
| `textbook.md` | `['#type/memory', '#status/alive', '#evolution/graph', '#role/…']` |
| `isle_client.md` | `['#type/agent', '#status/dead', '#evolution/graph', '#role/…']` |
| `evolution_superguard.md` | `['#type/project', '#status/alive', '#evolution/graph', '#role/…']` |
| `gardener.md` | `['#type/agent', '#status/dead', '#evolution/graph', '#role/…']` |
| `paranoidx.md` | `['#type/pipeline', '#status/alive', '#evolution/graph', '#role/…']` |
| `dj.md` | `['#type/agent', '#status/dead', '#evolution/graph', '#role/…']` |
| `archive.md` | `['#type/memory', '#status/alive', '#evolution/graph', '#role/…']` |
| `song_protocol.md` | `['#type/skill', '#status/alive', '#evolution/graph', '#role/…']` |
| `ai_eng_daily.md` | `['#type/skill', '#status/alive', '#evolution/graph', '#role/…']` |
| `music_pipeline.md` | `['#type/pipeline', '#status/dead', '#evolution/graph', '#role/…']` |
| `radio_cache.md` | `['#type/memory', '#status/dead', '#evolution/graph', '#role/…']` |
| `oracle.md` | `['#type/human', '#status/alive', '#evolution/graph', '#role/…']` |

Note: Dashboard files (`Pulse History Dashboard.md`) and protocol manifest files (`LIVING_CODE_MODEL_MANIFEST.md`) intentionally lack tags and are correctly skipped by the test's `skip_files` set.

## Test Impact

The `test_vault_tags()` test in `hermes-verify-all.py` now:
1. Uses `frontmatter.load()` instead of `Frontmatter.read_file()`
2. Skips non-node files: `INDEX.md`, `Graph Dashboard.md`, `Dead Nodes Dashboard.md`, `CATHEDRAL_CODE_MACHINE.md`, `Pulse History Dashboard.md`, `LIVING_CODE_MODEL_MANIFEST.md`
3. Checks all 3 tag categories: `#evolution/graph`, `#type/•`, `#status/•`
4. Passes 10/10 tests across 21 node files

## Reference

This fix is documented in `/home/thomas/.hermes/skills/...` as a session reference for future verification-suite maintenance. The pattern of `frontmatter.load()` → `p.metadata.get("tags", [])` is now the canonical approach for all new work with this library version.