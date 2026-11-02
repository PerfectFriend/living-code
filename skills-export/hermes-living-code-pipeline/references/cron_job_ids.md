# Living Code Agent Cron Job IDs
# Maps agent names to their cron job IDs for triggering

# Coder Agents
SuperGuard Coder: 9773866ed22c
Elemental Life Coder: f9365e6513e5
CyberTarot Coder: ecc3105fe44d
CyberTarot Full Coder: e66796ccbbb4
Elemental Life 2 Coder: 2e4da3acd07b

# Auditor Agents
LV-auditor: f683abe80fb5
Elemental Life Auditor: [Use SuperGuard Auditor for now - generic]
CyberTarot Auditor: [Use SuperGuard Auditor for now - generic]
Elemental Life 2 Auditor: [Use SuperGuard Auditor for now - generic]

# Lord Agents
SuperGuard Lord: 12aa48017088
Elemental Life Lord: [Use SuperGuard Lord for now - generic]
CyberTarot Lord: [Use SuperGuard Lord for now - generic]
Elemental Life 2 Lord: [Use SuperGuard Lord for now - generic]

# Producer Agents
SuperGuard Producer: 3afe931bdf6c
Elemental Life Producer: [Use SuperGuard Producer for now - generic]
CyberTarot Producer: [Use SuperGuard Producer for now - generic]
Elemental Life 2 Producer: [Use SuperGuard Producer for now - generic]

# Notes:
# - Some agents share cron jobs when they're generic (auditor, lord, producer)
# - For project-specific agents, you may need to create separate cron jobs
# - The wrapper script for producer extracts the project from the journal
# - To find current job IDs: hermes cron list