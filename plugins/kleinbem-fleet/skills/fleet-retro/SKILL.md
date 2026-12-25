---
name: fleet-retro
description: >-
  Post-session or post-PR retrospective in the kleinbem fleet: turn corrections, CodeRabbit
  catches and CI surprises into updates to AGENTS.md, ADRs, glossary, skills or checks. Load
  when asked for a retro or after a PR needed heavy steering.
disable-model-invocation: true
---
# Post-PR and post-session retro

Goal: fix the agent's environment so you never have to leave the same review comment twice.

## 1. Gather what went wrong

- **From the current session:** list every place Martin corrected direction, naming, scope, or tooling.
- **From a PR:** inspect review threads and CI failures:
  ```bash
  gh pr view <n> --json title,body,comments,reviews
  gh api repos/<owner>/<repo>/pulls/<n>/comments --jq '.[] | {path, line, body}'
  ```
- **From recent changes:** `jj log -r 'ancestors(@, 10)' --no-graph` and `jj diff -r <rev> --stat`.

## 2. Route each fix to the lowest-maintenance layer

Prefer deterministic enforcement over prose:

| Friction type | Where it belongs | Rule |
| --- | --- | --- |
| Deterministic rule (formatting, lint, structural check) | CI / `just check` / lint script | Automate it; don't rely on prose |
| Repo-specific gotcha, build/test command, or convention | Repo `AGENTS.md` | 1–3 lines, present-tense why/how |
| Hard-to-reverse choice or rejected alternative | Repo `docs/adr/NNN-<slug>.md` | Short: context, decision, rejected options |
| Domain term drift across DB / API / UI / prompts | Repo `GLOSSARY.md` | Canonical term + where it maps |
| Fleet-wide workflow or upstream repo pattern | `kleinbem/skills` (`plugins/*/skills/*/SKILL.md`) | Update existing skill; keep it concise |

## 3. Prune & graduate sediment

- Check for stale file paths and dead gotchas in repo docs:
  ```bash
  ~/.agents/skills/fleet-retro/scripts/check-doc-paths.sh AGENTS.md
  ```
- Delete gotchas or rules that no longer hold: wrong instructions cost more than missing ones.
- When the same prose rule in `AGENTS.md` or a skill has fired twice, graduate it into a CI check, lint rule, or script and cut the prose to one line naming the check.

## 4. Keep edits tight

- Propose the exact diffs before applying unless asked to land them directly.
- Never add debugging stories, dates, or "was X, now Y" history to code comments.
- If updating `kleinbem/skills` or a repo doc, create your own `jj` workspace from the workspace root or a conductor (`cd ~/Develop/github.com/kleinbem && just jj::ws-new <repo> <name>`), work in `<repo>.ws/<name>/`, and run the repo's check (`just check` in `skills`).
