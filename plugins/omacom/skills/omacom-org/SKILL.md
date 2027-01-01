---
name: omacom-org
description: >-
  Organization skill for the omacom GitHub organization (Omarchy Linux by DHH, formerly basecamp/omarchy): AI stance, bots, security reporting, channels and the repo table. Read after upstream-contributing, before the repository skill.
disable-model-invocation: true
---

# The omacom organization

Layer 2 of 3: read after `upstream-contributing`, before the repository skill; the repository
skill wins where they differ. omacom is the organization for Omarchy Linux (Quattro generation):
the distribution (omacom/omarchy), its package repo, ISO, Apple Silicon port and a few dozen
Omarchy apps. Omarchy moved here from basecamp/omarchy; old basecamp URLs redirect.
No org `.github` repo. Sources: each repo's files and recent PRs via `gh api`. As of 2027-01-01.

## 0. Org-wide hard rules

- **AI:** no written policy in any repo; AI-assisted PRs are reviewed normally and the
  maintainers run AI agents themselves. No disclosure in PRs (not required); omarchy's agent guide asks for one on agent-filed issues and comments (`omarchy-contributing`).
- **Bots on every PR:** Greptile Review (omarchy, omarchy-pkgs, hype, omasnap). The maintainers'
  triage agent **omarchybot** works on the same repos: it reproduces, labels, picks between duplicate
  PRs and closes on the maintainer's behalf; answer it like a maintainer. Its verdict comes first
  ("**Recommend: Hold**", "**Recommend: Don't merge**"; omarchy#24496, omarchy-pkgs#2533). Outside
  PRs merged after a "**Recommend: Merge**" and its `verified` and `ready` labels (hype#84, #85).
  It pushes
  fixes to your branch, or opens a replacement PR when the fork refuses the push (omarchy#24553,
  #24520), so leave "Allow edits by maintainers" on.
- **CI on fork PRs waits for a maintainer:** runs in omarchy, hype and omasnap stay at
  `action_required` until approved (hype#63, omasnap#232); omarchy-pkgs uses the `build-approved`
  label. No CI result on our PR isn't a failure; put local test results in the body.
- **No DCO, no CLA.** MIT unless a repo vendors an upstream component (kernel, mesa, m1n1).

## 1. Org-wide facts

- **Security:** privately to security@omarchy.org (omacom/omarchy `.github/SECURITY.md`), never
  in issues, Discord or social media.
- **Channels:** Discord (https://omarchy.org/discord) for support. Issue rules differ per repo:
  omacom/omarchy takes verified bugs only and sends ideas to its Discussions; check each repo's
  own templates and docs before filing.
- **Governance:** DHH decides and merges most of omacom/omarchy; regular contributors own areas
  (birkskyum: ARM hardware). Since late November 2026 Emir Beganović (`emirb`) also authors and merges
  on omarchy (120 commits in 2026-12) and omarchy-pkgs, and maintains the Greptile configs
  (omacom/omarchy#21048); ThePrimeagen joined on omarchy (87 commits in 2026-12, also merges).
  Packages build on `pkgs.omarchy.org` from omacom/omarchy-pkgs.

## 2. Repositories

| Repo | Repository skill | Notes |
|---|---|---|
| omacom/omarchy | `omarchy-contributing` | The distribution: shell, configs, `bin/`, migrations; default branch `quattro` |
| omacom/omarchy-pkgs | `omarchy-pkgs-contributing` | Arch PKGBUILD recipes, builder CI, package tooling |
| omacom/hype | `hype-contributing` | Markdown presentations (Qt 6, QML, CLI); packaging in omarchy-pkgs |
| omacom/omasnap | none yet | Screenshot editor; Martin's omacom/omasnap#232 open (first contact skipped the skill); omarchybot pushed a fix (a7cb81b, 2026-12-18) and holds it until a maintainer approves the workflows; on 2026-12-31 it dropped its `verified` label and the branch conflicts with `main`, so it needs a rebase (2027-01-01) |
| omacom/omarchy-iso | none yet | Installation image |
