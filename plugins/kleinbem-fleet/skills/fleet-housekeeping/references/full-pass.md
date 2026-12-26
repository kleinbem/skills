# Weekly full pass (read-only)

Run over the whole repository without pushing branches, committing to `main`,
opening PRs, or deleting branches. Every actionable finding becomes a bounded
GitHub issue (except security problems, which stay in your private summary).

## 1. Run deterministic scouts

Run from the repository root:

```bash
~/.agents/skills/arch-review/scripts/code-metrics.py all
~/.agents/skills/arch-review/scripts/upkeep-scout.sh
~/.agents/skills/fleet-retro/scripts/check-doc-paths.sh AGENTS.md
```

Run additionally when applicable:
- If `docs/architecture.md` exists:
  `~/.agents/skills/arch-review/scripts/check-arch-names.py docs/architecture.md`
- If the repo ships a web UI (Svelte/HTML/CSS):
  `~/.agents/skills/web-audit/scripts/ui-values.sh`
- Run the repo's dependency/advisory audit command (`cargo audit`, `npm audit`,
  `pip-audit`, `nix flake metadata`, etc.) if configured.

## 2. Verify before filing

- **Stale suppressions:** test-remove flagged `#[allow(`, `# noqa`,
  `eslint-disable`, or skipped tests inside a throwaway `jj` workspace
  (`just jj::ws-new <repo> hk-probe`), run the repo's checks, and immediately
  forget and delete the throwaway workspace (`jj workspace forget hk-probe &&
  rm -rf ../<repo>.ws/hk-probe`). Only file issues for suppressions whose
  removal actually passes checks.
- **Hotspots & coupling:** inspect the top `hotspots`, `coupling`,
  `indentation`, and `without-tests` hits. File at most one bounded split or
  boundary-test issue per genuinely tangled module.
- **Docs & rules into code:** flag stale paths/symbols in `AGENTS.md` or
  `docs/architecture.md`, and flag prose rules that should become CI checks.
- **Zombie issues:** list open issues referenced by already-merged PRs in your
  summary (do not auto-close unless confirmed done).
- **Security findings:** never file a public GitHub issue for an exploitable
  vulnerability or private detail; report it only in the private run summary.

## 3. Deduplicate and file bounded issues

Before creating any issue, search existing ones:

```bash
gh issue list -R <owner>/<repo> --label housekeeping --state all --search "<keywords>"
```

- Already open: comment only if the scope changed (new files, newer version).
- Previously closed as completed and regressed: open a new issue linking the
  old one.
- Previously closed as `not planned` or `wontfix`: do not reopen; mention in
  the summary only if it got worse.

Issue rules:
- Label every filed issue `housekeeping` (create the label if missing).
- **One PR can finish it:** group all stray UI tokens into one issue, all
  verified stale suppressions into one issue, one module split per issue, all
  patch/minor dep updates into one issue, and each major update into its own
  issue.
- State whether it is eligible for unattended auto-merge (small, safe, under
  150 non-test lines, no protected paths) or requires human review and why.
  **Never add the `automerge` label** — only Martin sets `automerge`.
- Cap at **10 new issues per run** (highest leverage first; list the rest in
  the summary).

## 4. Run summary

Report:
1. Issues opened or updated (URL + auto-merge vs review classification).
2. Findings held back by the 10-issue cap.
3. Security findings (private summary only, never filed publicly).
4. Zombie issues already resolved by merged PRs.
