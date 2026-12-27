# skills

Shared Claude/Antigravity/Codex agent skill plugins for the kleinbem fleet and upstream open-source orgs. `CLAUDE.md` is a symlink to this file.

## Layout

| Path | What lives here |
|---|---|
| `.claude-plugin/marketplace.json` | Marketplace catalog registering all plugin bundles under `plugins/`. |
| `plugins/kleinbem-fleet/` | Fleet operations, architecture review (`arch-review`), web auditing (`web-audit`), housekeeping (`fleet-housekeeping`), unattended work (`unattended-work`), release, jj, and NixOS skills + helper scripts. |
| `plugins/<upstream-org>/` | Per-organization and per-repository upstream contributing guides (e.g. `plugins/block/`, `plugins/ggml-org/`, `plugins/hyprwm/`, `plugins/determinatesystems/`). |
| `justfile` | Local validation and sync helpers. |
| `docs/architecture.md` | Plugin structure, script boundaries, and conventions. |

## Conventions

- Every skill lives in `plugins/<plugin>/skills/<skill-name>/SKILL.md` with valid YAML frontmatter (`name`, `description`).
- Supporting scripts live under `<skill>/scripts/` and must be executable, hermetic, and zero-dependency where practical (Python stdlib, POSIX/bash, Node 22 built-ins).
- Register every new plugin directory in `.claude-plugin/marketplace.json` and include a `plugins/<plugin>/.claude-plugin/plugin.json`.
- Verify changes with `doc-paths.py` and skill self-tests (e.g. `node .../visual-audit.mjs --self-test`) before opening a PR.
