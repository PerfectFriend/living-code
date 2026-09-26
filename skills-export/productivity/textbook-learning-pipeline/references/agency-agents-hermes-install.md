# Agency Agents Hermes Plugin Installation Reference

## Quick Install Commands
```bash
# Clone repo
cd /tmp && git clone https://github.com/msitarzewski/agency-agents.git
cd agency-agents

# Generate Hermes plugin (lazy router)
./scripts/convert.sh --tool hermes

# Install plugin to ~/.hermes/plugins/
./scripts/install.sh --tool hermes

# Restart Hermes session to load plugin
```

## Plugin Structure
```
/home/thomas/.hermes/plugins/agency-agents-router/
├── __init__.py          # 4 lazy tools
├── plugin.yaml          # Manifest
└── data/agents.json     # 270 agents on-disk
```

## 4 Tools Exposed
| Tool | Purpose |
|------|---------|
| `agency_agents_search` | Find specialists by query/division |
| `agency_agents_inspect` | Read agent metadata or full body |
| `agency_agents_load` | Compose specialist prompt for task |
| `agency_agents_delegate` | Delegate via Hermes `delegate_task` |

## Usage Flow
```python
# 1. Search
result = agency_agents_search({"query": "RAG pipeline", "division": "engineering"})

# 2. Load specialist context
prompt = agency_agents_load({"slug": "rag-pipeline-engineer", "task": "Build RAG for SuperGuard"})

# 3. Or delegate to subagent
result = agency_agents_delegate({
    "slug": "rag-pipeline-engineer",
    "task": "Design hybrid search for SuperGuard logs",
    "toolsets": ["terminal", "file", "web"]
})
```

## Key Agents for Our Projects
| Project | Agents |
|---------|--------|
| SuperGuard | Backend Architect, DevOps Automator, SRE, Security Architect, RAG Pipeline Engineer |
| Hermes | Developer Tooling Engineer, MCP Builder, Desktop App Engineer, Git Workflow Master |
| ParanoidX | Network Engineer, Embedded Firmware Engineer, Penetration Tester |
| Living Code | Autonomous Optimization Architect, Multi-Agent Systems Architect |

## Recommended Project Instruction
```text
Use the agency-agents-router plugin. Search the Agency roster for the right
specialists, then load or delegate only the specific agents needed for each
part of the project. Keep routing lazy: do not preload the full Agency roster.
```

*Added: 2026-08-22 | Source: msitarzewski/agency-agents repo*