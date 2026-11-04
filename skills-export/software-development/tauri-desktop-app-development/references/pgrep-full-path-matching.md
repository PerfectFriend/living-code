# pgrep -f vs -x for Full-Path Processes

## Problem
`pgrep -x processname` matches only the process COMM (executable name, truncated to 15 chars). If a binary is launched via its full path (e.g. `/home/user/build/cache/release/nexxusd`), `pgrep -x` can miss the process depending on kernel and how it was started.

## Solution
Use `pgrep -f` to match against the full command line (all args):

```bash
# Wrong — may miss processes launched via full path
pgrep -x nexxusd

# Right — matches any part of the full command line
pgrep -f "nexxusd.*store.redb"
```

## Use Cases
- Detecting if a daemon is already running before launching a second instance
- Avoiding redb lock conflicts from duplicate processes
- .desktop file Exec lines that check before launching