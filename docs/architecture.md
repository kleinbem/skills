# Architecture

High-level layout and boundaries for the `skills` marketplace repository.

## System Overview

```mermaid
flowchart LR
  Catalog[".claude-plugin/marketplace.json"] --> Fleet["plugins/kleinbem-fleet/ (fleet skills & audit scripts)"]
  Catalog --> Upstream["plugins/<org>/ (upstream contributing skills)"]
  Fleet --> Agents["Coding Agents & Scheduled Timers"]
  Upstream --> Agents
```

## Layout & Key Entry Points

| Path | Role | Key Entry Points |
|---|---|---|
| `.claude-plugin/marketplace.json` | Root plugin catalog consumed by agent harnesses. | `.claude-plugin/marketplace.json` |
| `plugins/kleinbem-fleet/skills/arch-review/` | Complexity hotspot metrics (`code-metrics.py`), upkeep scouting (`upkeep-scout.sh`), and architecture doc name validation (`check-arch-names.py`). | `plugins/kleinbem-fleet/skills/arch-review/scripts/code-metrics.py`, `plugins/kleinbem-fleet/skills/arch-review/scripts/check-arch-names.py` |
| `plugins/kleinbem-fleet/skills/web-audit/` | Headless Chromium WCAG AA & DOM auditor (`visual-audit.mjs`) and CSS literal/token scanner (`ui-values.sh`). | `plugins/kleinbem-fleet/skills/web-audit/scripts/visual-audit.mjs`, `plugins/kleinbem-fleet/skills/web-audit/scripts/ui-values.sh` |
| `plugins/kleinbem-fleet/skills/fleet-housekeeping/` | Weekly automated drift and upkeep audit procedure. | `plugins/kleinbem-fleet/skills/fleet-housekeeping/SKILL.md` |
| `plugins/kleinbem-fleet/skills/unattended-work/` | Safe unattended issue selection (`pick-issue.sh`) and PR workflow. | `plugins/kleinbem-fleet/skills/unattended-work/SKILL.md` |
| `plugins/<org>/` | Scoped upstream organization and repository contributing guides. | `plugins/block/`, `plugins/ggml-org/`, `plugins/determinatesystems/` |

## Invariants

1. **Zero external runtime dependencies in scripts:** Audit scripts under `plugins/kleinbem-fleet/skills/*/scripts/` rely only on Python 3 stdlib, bash/coreutils, or Node 22 built-ins.
2. **Self-tested scripts:** `visual-audit.mjs --self-test` verifies color parsing, WCAG contrast math, and CLI argument handling without launching Chromium.
3. **Clean process teardown:** Scripts spawning browsers or child processes wait for child exit before cleaning temporary directories.
4. **Catalog integrity:** Every plugin directory under `plugins/` carries a valid `plugins/<plugin>/.claude-plugin/plugin.json` and is indexed in `.claude-plugin/marketplace.json`.
