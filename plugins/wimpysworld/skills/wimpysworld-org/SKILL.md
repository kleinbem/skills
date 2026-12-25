---
name: wimpysworld-org
description: >-
  Organization skill for Wimpy's World (wimpysworld/*: nothing-but-nix, deb-get, nix-config, sidra, tailor): security reports, how the repos are run, and the repo table. Read after upstream-contributing, before the repository skill.
disable-model-invocation: true
---

# The wimpysworld organization

Layer 2 of 3: read after `upstream-contributing`, before the repository skill; the repository
skill wins where they differ. `wimpysworld` is a GitHub organization run by one maintainer
(`@flexiondotorg`). Its `.github` repo holds a README, a licence, `dependabot.yml`, since
2026-11-24 (78dd928) a `profile/README.md` mirrored by `sync-profile.yml`, and the reusable
`rerun-unacquired.yml` (retries jobs that got no runner): no org-wide `CONTRIBUTING.md` or
templates. Sources: each repo's own files and `wimpysworld/tailor`'s `swatches/`. As of 2026-12-25.

## 0. Org-wide hard rules

- No org-wide CLA, DCO or check. The policies come from Tailor's `swatches/CONTRIBUTING.md`,
  copied verbatim into each fitted repo (identical in nothing-but-nix, deb-get and tailor as of
  2026-12-01): the AI rules (no AI identity in trailers, optional `Assisted-by:`, answer reviews
  yourself) and, since Tailor 0.8.1, the "Issue and pull request rules": complete template,
  maintainer-accepted issue before a feature PR, one change per PR, no unsolicited rewrites;
  breaking them gets the issue or PR closed without review. Details in the repo skills.
- Repo settings come from the maintainer's own tool `wimpysworld/tailor` (`.tailor.yml` in each
  repo): rulesets named `Tailor`, required checks set there. Tailor can now also limit PR creation
  to collaborators (wimpysworld/tailor#186); the shared default stays `all`.
- PRs are reviewed by `cubic` (AI) and by the accounts `sith-skrye` and `sith-zannah`
  (nothing-but-nix#72, #76, tailor#186).

## 1. Org-wide facts

- **Security:** private vulnerability reporting (Security tab, "Report a vulnerability"), per
  each repo's `SECURITY.md`. Martin files security reports.
- **Channels:** GitHub issues. Discussions are off on nothing-but-nix. The org profile links a
  Wimpy's World Discord (`wimpysworld.io/discord`).
- One maintainer writes and merges almost everything (nothing-but-nix: 35 of the last 46 merged
  PRs); outside PRs get reviewed in detail and can take days to weeks.

## 2. Repositories

| Repo | Repository skill | Notes |
|---|---|---|
| wimpysworld/nothing-but-nix | `nothing-but-nix-contributing` | GitHub Action that frees runner disk for a btrfs `/nix`; kleinbem/nix-config's nvme cache build uses it |
| wimpysworld/deb-get | none yet | apt-get for third-party .debs |
| wimpysworld/nix-config | none yet | the maintainer's own NixOS config |
| wimpysworld/tailor | none yet | repo-settings tool behind the `Tailor` rulesets |

A repo with "none yet" gets its repository skill before our first contribution
(`upstream-contributing`, "First contact").
