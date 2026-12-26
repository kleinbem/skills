---
name: arch-review
description: >-
  Architecture review for kleinbem app repos: glossary and ADRs, jj hotspots, shallow modules,
  duplicated logic, coupled tests, deep-module consolidation with merge-danger triage. Load
  before major refactors or when an app repo feels cluttered.
disable-model-invocation: true
---
# Architecture and domain-alignment review

Strategic check against tactical "vibe-coded" drift in application repos (not needed for routine NixOS or single-package bumps).

## 1. Ground in domain docs first

- Check `AGENTS.md`, `GLOSSARY.md`, and `docs/adr/` if present.
- If `GLOSSARY.md` or `docs/adr/` doesn't exist yet in an active app repo, don't generate a whole-repo doc up front—mint terms and record hard-to-reverse decisions only for the hotspot you're touching.
- Flag places where UI, backend, database, and prompts use different names for the same entity.

## 2. Scan hotspots, coupling & upkeep

Run the read-only scout scripts from the repo root before reading random files:
```bash
~/.agents/skills/arch-review/scripts/code-metrics.py all
~/.agents/skills/arch-review/scripts/upkeep-scout.sh
~/.agents/skills/arch-review/scripts/check-arch-names.py docs/architecture.md
```
Use subcommands (`hotspots`, `coupling`, `indentation`, `without-tests`, `--top N`, `--json`, or a subdirectory argument) to zoom in. Add `.code-metricsignore` (gitignore syntax) when generated files or docs dominate the output. When `docs/architecture.md` exists, `check-arch-names.py` verifies its backticked paths, CamelCase/snake_case symbol names, and Mermaid diagram syntax (add `.arch-namesignore` for intentional external/runtime names).

Inspect high-churn and tightly coupled modules for four smells:
1. **Shallow / pass-through modules:** wrappers that add indirection without hiding complexity.
2. **Duplicated business logic:** near-identical flows across handlers, commands, or components.
3. **Brittle implementation-coupled tests** (and high-churn `without-tests` files): tests asserting internal helpers rather than behavior at a narrow boundary.
4. **Stale suppressions & zombie issues:** test-remove flagged `#[allow(`, `# noqa`, `eslint-disable`, or skipped tests in a throwaway jj workspace, and close issues already landed by merged PRs.

## 3. Propose deep-module consolidations

- Group related logic into **deep modules**: simple, narrow public entry points hiding substantial implementation.
- Write unit/integration tests against the module's public entry points so internals can be refactored without test churn.
- Size each proposed refactor as a single bounded task (~150k-token session) rather than one giant sweep.

## 4. Tag PRs with merge danger

When opening a PR from an architecture or feature pass, include a short **Merge Danger** block in the PR body:
- **Door:** `two-way` (easy to revert/fix forward) or `one-way` (schema drop, data migration, external side effects).
- **Blast radius:** `small` / `medium` / `large` and which hosts/users/modules it touches.
- **Evidence:** exact test/build/screenshot output observed after the final edit.
