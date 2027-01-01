---
name: jetpack-nixos-contributing
description: Use when preparing an issue or PR for anduril/jetpack-nixos (NixOS on NVIDIA Jetson, with kernels, firmware, flashing and CUDA), or when building it on NixOS; covers AGENTS.md (Simplified Technical English, devkits only), the PR template, CI (eval plus checks), commit prefixes and who merges.
disable-model-invocation: true
---

# anduril/jetpack-nixos Contribution Workflow

Layer 3 of 3: read `upstream-contributing` and `anduril-org` first (as files,
`~/.agents/skills/<name>/SKILL.md`). This skill holds only what is specific to jetpack-nixos and
wins where they differ.

Sources of truth in the repo: `AGENTS.md` (since #626, 2026-12-09), `README.md`,
`UPGRADE_CHECKLIST.md`, `.github/PULL_REQUEST_TEMPLATE.md`,
`.github/workflows/{ci,ci-25.11,ci-26.05,ci-unstable}.yaml`, `.github/nix-flake-check-ci.sh`,
`treefmt.nix`. No `CONTRIBUTING.md`, `CODEOWNERS`, issue templates or `SECURITY.md`. Summary as of
2027-01-01 (`master` `bac51fd` of 2026-12-18).

MIT, about 510 stars, default branch `master`. Elliot Berman (`elliotberman`) merged 55 of
the last 60 PRs (Josh Hoffer, `Princemachiavelli`, 3; `sm1ll3r` 2); Daniel Fullmer
(`danielfullmer`), the original author, still files issues and reviews.

## 0. Hard rules that decide the agent's role

- **No AI policy.** `AGENTS.md` has no rule on disclosure or trailers. Merged commits carry
  `Co-Authored-By: Claude …` or "Generated with Claude Code" (12 of the 211 commits since
  2026-08-01, from both employees and outside contributors). The agent drafts, Martin reviews and
  posts; that trailer is fine on agent-written commits. No disclosure line (not required).
- **Writing style** (`AGENTS.md`): "Use ASD-STE100 Simplified Technical English (STE) for all text
  you write. This includes commit messages, PR descriptions, comments, and docs." Short sentences,
  one idea each, active voice, simple words, the same word for the same thing.
- **Scope** (`AGENTS.md`): devkits only. Support for other carrier boards is out of scope; a generic
  fix must not be specific to a carrier board, or must also affect devkits. "Before you add a patch,
  show that the bug can occur on a devkit with a base NixOS devkit closure."
- No issue-first rule: small fixes go straight to a PR. Earlier kernel-config reports went issue →
  PR (#25 → #28, IPv6 rpfilter options); either works.
- No CLA, no DCO check (a few commits carry `Signed-off-by:` voluntarily).

## 1. Before starting

- Search: `gh search issues --include-prs --repo anduril/jetpack-nixos <terms>`. Search the
  Kconfig names and the component (`kernel`, `optee`, `flash`), not only the symptom.
- Kernel config lives per L4T release: `pkgs/kernels/r35/default.nix` (JetPack 5),
  `r36/` (JetPack 6), `r39/` (JetPack 7), plus `pkgs/kernels/common-arch.nix`. A config change
  usually belongs in all three; say which ones you tested.
- Duplicates get closed quickly with a pointer (#509 → #502); check open PRs' files
  (`gh pr view <N> --json files`).

## 2. Designing the change

- Kernel options go into the `structuredExtraConfig` block next to the related ones, with a short
  comment why (see the "So nat.service and firewall work" block). `ignoreConfigErrors = true`
  hides options that don't apply, so prove an option took effect in the built `.config`.
- Keep personal tooling out of the diff (#574: "Use `.git/info/exclude`").
- Reviewers suggest exact replacements with GitHub suggestions (#574, #577, #616); apply them as
  given.
- A backported patch keeps the upstream commit's message and author, with a note on what changed to
  make it apply; `elliotberman` asks for it (#610, #620, #621).
- `AGENTS.md`, "Coding style": no refactors, cleanup or unrelated fixes in the same change (report
  them as a separate issue), comments only for the why, the simplest code that is correct, no
  options nobody asked for, no error handling for states that cannot occur.

## 3. Building and validating on NixOS

- `AGENTS.md`: run `nix flake check` before a push (it also checks the formatting) and build the
  derivations the change affects, e.g.
  `.#nixosConfigurations.<affectedConfiguration>.config.system.build.toplevel`.
- CI (`ci.yaml` on the locked nixpkgs 26.11, plus `ci-26.05`, `ci-25.11` and nightly `ci-unstable`,
  which skip the formatting check; x86_64 runners) evaluates every
  `nixosConfigurations.*.config.system.build.toplevel` and `packages.x86_64-linux` through `nix-eval-jobs`, then
  builds `checks.x86_64-linux` (`.github/nix-flake-check-ci.sh`). `packages.aarch64-linux` is
  neither evaluated nor built, so check those yourself. Run it locally:
  `nix shell nixpkgs#nix-eval-jobs nixpkgs#jq --command ./.github/nix-flake-check-ci.sh`.
- Builds are aarch64. Build on the Orin (or another aarch64 builder), not under emulation on the
  workstation, and test on hardware: the PR template asks which SoM and carrier board.
- For a kernel option: build the kernel's `configfile` and grep `CONFIG_<X>`, then check
  `/proc/config.gz` on the device after the reboot.
- Formatting: `nix fmt` (treefmt).

## 4. Commits

- Subject `<component>: <what>` (`kernels:`, `optee:`, `uefi-firmware:`, `flash-script:`,
  `modules:`, `r36:`); Conventional Commits (`fix(optee): …`) appear too. Merge commits, rarely a
  squash (#627): each commit message stays in history. `AGENTS.md`: "Keep the commit history clean,
  like a patch series. Each commit is one logical change", fixups squashed (also asked on #620).

## 5. Pull request

- Keep the template's two sections, `Description of changes` and `Testing`; Testing names the
  SoM and carrier board (for Martin: Orin Nano Super devkit, JetPack 7).

## 6. CI and bots

- No AI reviewers, no stale bot, no labels in use. Fork PR workflows may need approval.

## 7. What the history shows

Measured 2027-01-01 (commands in `contribution-skill-authoring`, section 3):
- Fork PR merge times, last 40 merged, hours: median about 37, from 0 to 442 (employees also work
  from forks, so every PR counts as one).
- Closed unmerged fork PRs: superseded or duplicate (#496 → #521, #509 → #502, #618 → #616,
  #635 → #639, #607 → #640), or withdrawn by the author (#525, #624).
- 2026-12-01 to 2027-01-01: 22 PRs merged from 12 authors, none after 2026-12-18, e.g.
  `elliotberman` 4, `RiceChips1000` 3 (#613, #614, #636), `rlfishback` 2 (#609 JP7.2.2, #629),
  `pwboettcher` 2 (#620, #640).
- Many reported issues stay open without an answer (#503, #482, #465): an issue alone may sit; a
  PR with the fix moves faster. Our #593 (nftables options, 2026-11-07) got no maintainer reply and
  was closed by an outside PR, #640, on 2026-12-17.

## 8. Our setup and current threads

- No fork yet; clone at `~/Develop/github.com/anduril/jetpack-nixos`. kleinbem/nix-hardware pins
  it (`orin-nano.nix`, an Orin Nano Super on JetPack 7 since kleinbem/nix-config#884).
- nix-hardware carries the `nftables-fleet` kernel patch for the NixOS nftables firewall;
  tracking: kleinbem/nix-hardware#107 (open; upstream: anduril/jetpack-nixos#593).
  #640 (`7bfdd85`, 2026-12-17) sets `NF_CONNTRACK_MARK`, `NFT_CT` and `NFT_FIB_{INET,IPV4,IPV6}` in
  r35, r36 and r39. Our lock has it (`bac51fd`), and kleinbem/nix-hardware#163 cut the patch down
  to what is left: `NFT_REDIR`, `NFT_LIMIT`, `NFT_HASH`, `NFT_NUMGEN`, `NFT_QUOTA`, `NFT_OBJREF`,
  `NFT_CONNLIMIT`. #646 (open, 2026-12-28, no review yet) adds `NFT_LIMIT` to r35, r36 and r39:
  drop that option from the patch once it is merged and in our lock.

## Review checklist

- The change covers r35, r36 and r39 where it applies, or says why not (section 1).
- Kernel options were proven in the built `.config`, not only set (section 2).
- The local eval script and `nix flake check` pass (section 3).
- The bug occurs on a devkit; nothing is specific to another carrier board (section 0).
- Backported patches keep the upstream commit message and author (section 2).
- Texts follow Simplified Technical English (section 0).
- The PR body keeps both template sections and names the tested board (section 5).
