---
name: omarchy-contributing
description: Contribution rules for omacom/omarchy (formerly basecamp/omarchy), the Omarchy distribution's desktop, configs, bin/ commands and migrations; covers bugs-only issues, Discussions and Discord routing, the omarchybot triage agent, duplicate PRs, the PR template and screenshot check, tests, and our nix-omarchy threads. Not the desktop usage skill `omarchy`.
disable-model-invocation: true
---

# omacom/omarchy

Layer 3 of 3: read `upstream-contributing` and `omacom-org` first (as files,
`~/.agents/skills/<name>/SKILL.md`). This skill holds only what is specific to omacom/omarchy and
wins where they differ. The skill `omarchy` (no suffix) is Omarchy's own usage skill for the
desktop, shipped by nix-omarchy; it is not about contributing.

Sources of truth in the repo: `AGENTS.md` (`CLAUDE.md` is `@AGENTS.md`), `agents/skills/*.md`,
`default/agents/skills/omarchy-contribute/SKILL.md` (Omarchy's own guide for agents filing for a user),
`docs/testing.md`, `.github/pull_request_template.md`, `.github/ISSUE_TEMPLATE/{bug.yml,config.yml}`,
`.github/SECURITY.md`, `.github/CODEOWNERS`, `.github/workflows/{test.yml,visual-evidence.yml,i18n-*.yml}`,
`.greptile/config.json`. There is no `CONTRIBUTING.md`. As of 2027-01-01.

Shape: DHH's project, very busy. About 5500 open PRs and 3000 open issues;
`quattro` gets dozens of commits a day. The repo moved from basecamp/omarchy (old links redirect).

## 0. Hard rules that decide the agent's role

- **Issues are for verified bugs only.** `config.yml`: blank issues off; "GitHub issues should be
  used for verified bugs only." The one form (`bug.yml`) asks for system details and "What's
  wrong?" plus `omarchy-debug` output. Feature ideas go to Discussions → Suggestions; support and
  "is this a bug?" go to Discord (https://omarchy.org/discord).
- **AI:** no ban. Omarchy's own agent guides tell agents to file with `gh`, and
  `omarchy-contribute` asks an agent-filed issue or comment to end with "Filed by <model name> via
  <agent harness>." Outside PRs with `🤖 Generated with [Claude Code]` get reviewed normally
  (omacom/omarchy#16260). So: agent drafts, Martin reviews and posts; issues and comments end with the "Filed by" line
  that guide asks for, PRs get no disclosure (not required).
- **Branch:** PRs target `quattro` (default). `master` (Omarchy 3.x, last commit 2026-08-14) and
  `dev` (last 2026-09-28) are dead for contributions.
- **One problem per PR** (template comment, `AGENTS.md` "Git": atomic commits).

## 1. Before starting

- Duplicates are the main reason outside PRs get closed: "Closing as a duplicate of #18302, which
  … was opened first" (dhh on #18351); the earlier PR wins unless it has a defect. Search issues
  and PRs by symptom and fix words, then check the changed files of all open PRs (`--search`
  only reads titles, bodies and comments; with ~5500 open PRs this takes several minutes):
  `gh pr list -R omacom/omarchy --state open --limit 10000 --json number,title,files --jq '.[] | select(any(.files[].path; contains("<path>"))) | "#\(.number) \(.title)"'`
  (`gh pr list --json files` caps at 100 files per PR; for any PR returning 100 files, check `gh api --paginate repos/omacom/omarchy/pulls/<N>/files --jq '.[].filename'`).
- If a fix PR already exists, don't open another; a 👍 on the PR going forward (omarchybot names
  it) is the useful signal. Comment only with something new: a case the PR misses, a reproduction
  on different hardware.
- Bugs in a program Omarchy only installs belong upstream of that program, unless Omarchy's config
  or packaging causes them (`omarchy-contribute`). Packaging bugs go to omacom/omarchy-pkgs.

## 2. Designing the change

- Follow `AGENTS.md` and the `agents/skills/<area>.md` it names for the area (bin commands,
  install scripts, shell/QML, migrations, visual verification; since #26070 also
  `snapdragon-compatibility.md` for bringing up a Snapdragon laptop across omarchy-pkgs and omarchy).
- Bash: `#!/bin/bash`, two-space indent, `[[ ]]` and `(( ))`, Omarchy helpers (`omarchy-pkg-add`,
  `omarchy-cmd-present`, `omarchy-notification-send`) instead of raw commands.
- A change to a shipped `config/` file also needs a migration under `migrations/` that fixes
  existing users' `~/.config` copies; edit symlinked configs through the link
  (`sed -i --follow-symlinks`, omarchybot's fix on #8055). An account outside `wheel` runs
  migrations with every `sudo` step left out, so keep a user's own changes out of `sudo` steps
  (`agents/skills/migrations.md`, aa3be030, #24764).
- A file under `default/` that must be installed system-wide (systemd unit, hook) also needs an
  omarchy-pkgs PR for the stable and `-dev` PKGBUILDs with `pkgrel` bumps, linked from the omarchy
  PR (`AGENTS.md` "Packaging & System Paths", #23071).
- Platform names are fixed (`x86`, `aarch64`, `aarch64-apple`, …); workarounds go upstream first.
- Tests only where they catch a regression (`AGENTS.md` "Tests": no tests for config values or
  migrations unless they hold logic; a fix with logic gets one test that fails on the base). Never
  hardcode translated strings in a test (#23288).

## 3. Building and validating on NixOS

- `./test/all` (CLI + shell tests) is what CI runs, inside the current release's VM image
  (`test.yml`). Run the area's file directly: `bash test/shell.d/<area>-test.sh >/tmp/x.log 2>&1`.
- `./test/all`, `./test/shell` and a test file run directly start their own hidden nested Hyprland
  (#23438); run anything else that opens windows with `./test/headless <command>`. Never set
  `OMARCHY_TEST_USE_LIVE_COMPOSITOR=1` outside a disposable VM.
- On NixOS compare a failing file against unmodified `quattro` before blaming the change.
- Go cores under `cmd/` have their own tests: CI runs `gofmt -l`, `go vet ./...` and
  `go test -race ./...` in each before the VM starts (`test.yml`, `docs/testing.md`, #24936).
- QML under `shell/` must pass qmllint (`test/shell.d/qmllint-test.sh` with `shell/.qmllint.ini`,
  part of `./test/all` since #20549); it skips when qmllint is missing, so put it on the PATH
  (`nix shell nixpkgs#qt6.qtdeclarative`).
- Visual changes need before/after screenshots (`agents/skills/visual-verification.md`).

## 4. Commits

- Atomic, "succinct and describe the change" (`AGENTS.md`). No prefix convention. Mostly squash
  merge (the PR title becomes the commit); some PRs land as merge commits (#18624, #20513).

## 5. Pull request

- Title: a plain imperative sentence describing the user-visible effect, no prefix ("Share the
  selected region relative to its monitor", "Keep the Yoga Slim 7x asleep in deep suspend with the
  lid open").
- Template sections stay: **What changes**, **Verification** ("'Tests pass' alone isn't
  enough"), **Screenshots**. With nothing visible, one line: `No visible change: <why>`.

## 6. CI and bots

- `Tests` (`test.yml`, VM image of the current release), `i18n-check`,
  `Check visual evidence` (not required; fails when a PR touching shell/config/themes/packages has
  no screenshot or `No visible change:` line; editing the body reruns it).
- Fork runs wait for a maintainer's approval and can expire unrun (#8055, #9919). Once approved, they
  run in four shards on GitHub's `ubuntu-26.04` runners (`docs/testing.md`).
- `.github/CODEOWNERS`: changes to workflows, CI and the Greptile config request @emirb (#21468).
- **Greptile Review** comments on every PR; Copilot review appears on some. `.greptile/config.json`
  (#21048) gives it omarchy-iso, omarchy-pkgs and omarchy-mac-pkgs as context and tells it to check
  cross-repo claims there and not flag translations that follow reviewed English text. Its scoped
  rules (#21133, #21184, #21453, #21986) say what it looks for: migrations that always finish, no blocking
  work at Hyprland startup, boot and Secure Boot, privileges, credentials, `$OMARCHY_PATH` and platform
  helpers, an event-driven shell, hardened workflows, tests that prove behavior, docs that match the code.
- **omarchybot** is the maintainers' triage agent (its comments name Codex High, Claude Opus 5.5 High
  and others). It reproduces bugs on disposable Omarchy workers, labels, pushes fixes to contributor
  branches, opens its own fix PRs, picks which duplicate goes forward, and closes others "at the
  maintainer's request". Verdict lines and replacement PRs: `omacom-org`. Treat its comments as
  maintainer-side review: answer them like a human's.
- Community AI reviewers (`llstrk`'s "Automated AI review") also comment; not maintainers.

## 7. What the history shows

As of 2027-01-01 (last 100 merged PRs, from 2026-12-30):
`gh pr list -R omacom/omarchy --state merged --limit 100 --json isCrossRepository,author,mergedBy`
- 6 of 100 merged PRs came from forks; merged in 0-23 h. Authors: dhh 58, omarchybot 34,
  emirb 2. Mergers: dhh 65, omarchybot 34, ThePrimeagen 1.
- Since 2026-12-01: 1108 PRs merged, 1178 closed unmerged. Of 100 closed since 12-26, 82 came from
  forks. The largest group that week: PRs for Voxtype and Hex, which dhh closed when he dropped both
  (#26032, #26063). Then duplicates or superseded PRs (#24946 for #24772, #25981 for #25982) and
  PRs their own authors withdrew.
- A verified outside fix can still wait months: #8055 (region share offset) was opened 2026-08-24,
  verified by omarchybot 2026-09-28, still open 2027-01-01 with three duplicates.
- Commits on `quattro` in 2026-12: 1454; Omarchybot 416, dhh 359, Omabot 203, Emir Beganović 120,
  ThePrimeagen 87.
- dhh rejects per-device divergence: "system has to be consistent across all devices running
  omarchy" (#17931).

## 8. Our setup and current threads

- Downstream: kleinbem/nix-omarchy vendors `quattro` for NixOS. Fork `kleinbem/omarchy` (not
  created yet); clone `~/Develop/github.com/omacom/omarchy`, remotes `origin` upstream, `fork` ours.
- omacom/omarchy#12391: share-picker region command uses slurp's global `%x,%y` instead of
  output-relative `%X,%Y,%W,%H`; offset or black share on any monitor not at 0,0. Fix going
  forward: omacom/omarchy#8055 (duplicates #15120, #16260, #16417; issue duplicate #16255). This is
  the report kleinbem/nix-omarchy's `pkgs/hyprland-preview-share-picker.nix` pin comment links
  (kleinbem/nix-omarchy#6); the pin moves past the picker's v0.3.1 once #8055 lands.
  On 2027-01-01 both are open; #8055 last moved on 2026-11-26, when its check expired unapproved.
- Our issue #20029 (floating windows lose their titlebar on a shorter scaled monitor, 2026-11-24) is open:
  omarchybot reproduced the unchanged window size within 25 minutes, but not the lost titlebar. No PR of
  ours yet (2027-01-01); org-level threads are in `omacom-org`.

## Review checklist

- Not a duplicate: open PRs' changed files checked for the touched paths (section 1).
- Base is `quattro`; one problem per PR.
- A shipped config change comes with a migration that follows symlinks (section 2).
- Template sections kept; Screenshots filled or `No visible change: <why>` (section 5).
- Verification lists what ran and what was seen, not "tests pass".
- Bash follows `AGENTS.md` style; tests only where they catch a regression.
- Issues and comments end with the "Filed by" line; PRs carry no disclosure (section 0).
