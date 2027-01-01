---
name: determinatesystems-org
description: >-
  Organization skill for Determinate Systems (DeterminateSystems/*: nix-src, nix-installer, determinate, determinate-nix-action, nix-installer-action, magic-nix-cache-action, flake-checker): no AI policy, CodeRabbit, security reports, channels, how the repos relate, and the repo table. Read after upstream-contributing, before the repository skill.
disable-model-invocation: true
---

# The DeterminateSystems organization

Layer 2 of 3: read after `upstream-contributing`, before the repository skill; the repository
skill wins where they differ. `DeterminateSystems` is the GitHub organization of the company
Determinate Systems (137 public repos, determinate.systems). Its `.github` repo holds
`CODE_OF_CONDUCT.md`, `README.md`, `profile/README.md`, a README template and one workflow that
regenerates the profile: no `CONTRIBUTING.md`, no `SECURITY.md`, no governance file, no org-wide
issue or PR templates. Sources: `DeterminateSystems/.github`, each repo's own files, check runs on
recent PRs, settings via `gh api`. As of 2027-01-01.

## 0. Org-wide hard rules

- **No AI policy.** Nothing in the org's `.github` repo, and nothing in the `CONTRIBUTING.md` of
  nix-src, nix-installer or nix-installer-action (grep for AI, LLM, assisted: no hits). nix-src
  removed the upstream NixOS/nix policy from its copy on purpose (details in
  `nix-src-contributing`). No disclosure (not required).
- **No CLA, no DCO.** Check runs on recent PRs of nix-src, nix-installer, determinate,
  determinate-nix-action and magic-nix-cache-action show builds, tests, `zizmor` and CodeRabbit
  only. `gh api repos/DeterminateSystems/<repo>/commits/<sha>/check-runs --jq '.check_runs[] | "\(.name) \(.app.slug)"'`
- **CodeRabbit reviews PRs** in nix-src, nix-installer and magic-nix-cache-action (check
  `CodeRabbit`, app `coderabbitai`). On determinate and determinate-nix-action the check is on
  some PRs (determinate#223, #227; determinate-nix-action#94) and not on others (determinate#222,
  determinate-nix-action#93). No `.coderabbit.yaml` in the repos. Answer its threads (shared
  rule).
- **Code of conduct:** `CODE_OF_CONDUCT.md` in the org `.github` repo (Contributor Covenant
  wording); conduct reports go to `support@determinate.systems`.

## 1. Org-wide facts

- **Security:** no `SECURITY.md` in the org `.github` repo or in the repos checked. Private
  vulnerability reporting is on for nix-installer and determinate-nix-action and off for nix-src,
  determinate, nix-installer-action, magic-nix-cache-action and flake-checker
  (`gh api repos/DeterminateSystems/<repo>/private-vulnerability-reporting --jq .enabled`). No
  security contact found on determinate.systems (`/.well-known/security.txt` is not served).
  Never a public issue; Martin decides how to report.
- **Channels:** GitHub issues per repo (Discussions are off in every repo in the table). Discord
  (`determinate.systems/discord`), linked from the org profile and named in nix-src's
  `.github/STALE-BOT.md` for help and for asking for a review. Org contact on its GitHub profile:
  `hello@determinate.systems`.
- **Internal tracker:** nix-installer's `CONTRIBUTING.md` says maintainers use a separate,
  non-public issue tracker for some tasks. Staff comments refer to it (nix-src#95: "Tracked
  internally as FH-822").
- **Who answers:** staff. In nix-src that is Eelco Dolstra (`edolstra`), `cole-h` and Graham
  Christensen (`grahamc`). `edolstra` is not a public org member
  (`gh api orgs/DeterminateSystems/public_members`), so the "Member" badge does not identify
  staff.
- **How the repos relate:** nix-src is the Determinate Nix CLI, a fork of NixOS/nix. Determinate
  Nix is that CLI plus the daemon `determinate-nixd` (nix-src `README.md`). It ships through
  nix-installer, the `determinate` flake (NixOS module) and determinate-nix-action, whose tags
  follow the Determinate Nix version (`v3.25.0`). Release builds are public on
  `https://install.determinate.systems`; `https://cache.flakehub.com` (FlakeHub Cache) needs a
  login (HTTP 401 without one).
- **NixOS/nix is a separate tracker with its own rules** (`nixos-org`, `nix-contributing`:
  Martin writes every text there). A text drafted for a DeterminateSystems repo is not reused
  there.

## 2. Repositories

| Repo | Repository skill | Notes |
|---|---|---|
| DeterminateSystems/nix-src | `nix-src-contributing` | Determinate Nix CLI (C++), fork of NixOS/nix; bug reports for `nix` under Determinate Nix |
| DeterminateSystems/nix-installer | none yet | Rust installer; own `CONTRIBUTING.md` (non-minor changes need an issue first) and PR template |
| DeterminateSystems/determinate | none yet | flake with the NixOS module for Determinate; no contribution files |
| DeterminateSystems/determinate-nix-action | none yet | GitHub Action that installs Determinate Nix; kleinbem/actions `nix-setup` pins it (`v3.25.0`) |
| DeterminateSystems/nix-installer-action | none yet | GitHub Action for the installer; own `CONTRIBUTING.md` and PR template |
| DeterminateSystems/magic-nix-cache-action | none yet | GitHub Actions cache for Nix; PR template only |
| DeterminateSystems/flake-checker | none yet | `flake.lock` health checks (Rust); no contribution files |

Not checked in detail: flake-checker-action, magic-nix-cache, update-flake-lock, flakehub-push,
fh, ci, flake-schemas. `DeterminateSystems/nix`'s description points to `determinate`.

A repo with "none yet" gets its repository skill before our first contribution
(`upstream-contributing`, "First contact").
