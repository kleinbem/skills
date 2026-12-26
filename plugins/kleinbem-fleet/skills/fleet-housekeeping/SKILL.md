---
name: fleet-housekeeping
description: >-
  Review and tidy code before opening a PR (short pass) or run a read-only
  weekly whole-repo hygiene scan that files bounded GitHub issues (full pass).
  Load before finishing a change, when asked for cleanup, or on a weekly
  housekeeping schedule.
---
# Fleet housekeeping

Two-mode code hygiene routine adapted from ArjanCodes/agent-baseline (MIT) for
`jj`-colocated `kleinbem` and `kleinbem-dev` repositories. Where a repo's
`AGENTS.md` states stricter rules, `AGENTS.md` wins.

## Modes

- **Short pass (before committing or opening a PR):** inspect your diff against
  base (`jj diff --from 'fork_point(main@origin | @)' --to @` or
  `git diff $(git merge-base HEAD origin/main)`), run the repo's real checks
  (`just check`, `cargo xtask preflight`, `pytest`, etc.), and ask the 9
  questions below. Fix findings that stay inside the files you already touch
  and preserve the PR's scope; file everything else as a bounded GitHub issue.
- **Full pass (manual cleanup or weekly schedule):** **strictly read-only** —
  no commits, branches, PRs, merges, or deleted branches. Follow
  [references/full-pass.md](references/full-pass.md) to scout the whole repo,
  deduplicate against existing issues, and file up to 10 bounded `housekeeping`
  issues (keeping any security finding private in your run summary).
- "Nothing to tidy" is a valid result.

## The 9 questions

1. **Shortest solution:** is this the smallest change that fully solves the
   problem, or can an existing helper or stdlib function remove new code?
2. **Simpler, same behavior:** can branches, states, or indirection be removed
   or straightened without losing behavior?
3. **Unused things:** remove dead code, unused parameters, types, CSS rules,
   test helpers, files, and dependencies (including anything this change made
   obsolete). Verify dependency usage by grepping imports.
4. **Cheap performance wins:** fix obvious repeated work inside loops/renders,
   redundant queries/reads, or quadratic scans when the fix adds no new
   machinery. Skip caches or speculative optimizations.
5. **Design:** no abstractions or extension points "for later". Keep each rule,
   format, or constant in one place, but prefer three clear lines over a
   premature helper. Split files that mix unrelated responsibilities.
6. **Easier to work on:** add a concise *why* comment or regression test where
   a future reader would trip. If you added, removed, or renamed a module,
   boundary, or key entry point, update `AGENTS.md` and `docs/architecture.md`
   in the same change.
7. **Rules into code:** if a Markdown rule in `AGENTS.md` or a skill has fired
   repeatedly and a machine can check it, graduate it into a lint/CI check and
   cut the prose to one line naming the check.
8. **Security (attacker view):** whenever touched code handles outside input,
   spawns commands, touches tokens/secrets, enforces permissions, or modifies
   `.github/workflows/` / IaC / deploy config, trace untrusted input end to
   end. Never push or open a public issue/PR for an exploitable vulnerability
   on a public repo — report it privately in your summary only.
9. **One look (UI changes):** if the change touches templates, components, or
   styles, run `~/.agents/skills/web-audit/scripts/ui-values.sh` and check
   light/dark themes, focus states, contrast, and wording via `web-audit`.

## Report

End with 1–2 lines stating what housekeeping tightened (or that it found
nothing) and links to any follow-up issues opened.
