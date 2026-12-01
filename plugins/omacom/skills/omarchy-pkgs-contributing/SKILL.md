---
name: omarchy-pkgs-contributing
description: Use when preparing an issue or PR for omacom/omarchy-pkgs (Omarchy Arch Linux package repository and PKGBUILD recipes), or updating Quickshell and Omarchy desktop packages; covers PKGBUILD guidelines, patch maintenance, Greptile AI review, and verification.
disable-model-invocation: true
---

# omacom/omarchy-pkgs Contribution Workflow

Layer 3 of 3: read `upstream-contributing` and `omacom-org` first (as files,
`~/.agents/skills/<name>/SKILL.md`). This skill holds only what is specific to `omarchy-pkgs` and wins
where they differ.

Sources of truth in the repo: `AGENTS.md` (for writing and shell style it defers to omacom/omarchy's
`AGENTS.md`), `README.md`, `docs/builds.md`, `docs/upstream-sources.md`,
`docs/rebuild-triggers.md`, `tests/pinned-sources.sh`, `tests/pgp-keys-vendored.sh`,
`.github/VOUCHED.td`, `.greptile/config.json`,
`.github/workflows/{build-pr.yml,test.yml,approve-pr.yml,auto-merge-pr.yml,check-shadowed.yml}`.
Summary as of 2026-12-01.

## 0. Hard rules that decide the agent's role

- **AI Policy:** no written policy; AI-assisted contributions are reviewed normally. No disclosure
  (not required).
- **PR Titles:** Clear free-form description prefixed with the package name: `<package>: <summary>`
  (e.g., `quickshell: drop synchronous scanDir to avoid Qt 6.11 plugin reload deadlock`).
- **Commits:** Conventional git commit messages; signed commits encouraged.
- **Reviewers & Bots:** `Greptile Review` runs automatically on PRs. Maintainers review and approve.
  Merges 2026-11-12 to 2026-12-01: Ryan Hughes 536, the omarchy-pkgs-merge bot 357, Emir Beganović
  60, dhh 4 (`git log origin/master --first-parent --since=2026-11-12 --grep='^Merge pull request'
  --format=%an | sort | uniq -c`).

## 1. Before starting

- Search open and closed issues and PRs: `gh search issues --repo omacom/omarchy-pkgs --include-prs <terms>`.
- Check open PRs touching the same package directory: `gh pr list --repo omacom/omarchy-pkgs --search "quickshell"`.
- Ensure changes maintain strict patch cleanliness: patches must apply with `--fuzz=0`.

## 2. Designing the change for PKGBUILDs

- Each package lives in `pkgbuilds/<package>/`:
  - `PKGBUILD`: Arch Linux package recipe.
  - `.omarchy/package.json`: Source tracking and automation metadata.
  - Any associated patches (`*.patch`) or system hooks (`*.hook`).
- Patches:
  - Keep patches minimal and well-documented with a clean patch header explaining the problem, the upstream
    context, and the fix.
  - Test that `git apply --check` or `patch -p1 --fuzz=0` applies cleanly without fuzz.
- PKGBUILD updates:
  - If a patch is modified or added, update the `sha256sums` or `b2sums` array in `PKGBUILD`.
  - Increment `pkgrel` by 1 when bumping packaging changes for the same upstream version; a recipe
    change without a `pkgver` or `pkgrel` bump doesn't rebuild (`AGENTS.md`).
  - Adding or changing a `pkgname`, `pkgbase`, `provides`, `replaces` or `arch` needs its line in
    `release/owners.json`: run `bin/release-owners <package>` on Arch and commit the result, never
    hand-edit it, never add an `approved` line yourself (`AGENTS.md`, #2590; `self-tests` fails
    otherwise).
  - Signing keys: no key fetching in builds or PKGBUILDs; every `validpgpkeys` fingerprint ships as
    `pkgbuilds/<package>/keys/pgp/<FINGERPRINT>.asc`, taken from the owner and checked
    (`AGENTS.md`, `tests/pgp-keys-vendored.sh`).

## 3. Verification & CI

- GitHub Actions (`build-pr.yml`) builds changed packages on `x86_64` and `aarch64` runner containers.
  Builds from new/unvouched contributors (not collaborators, not listed in `.github/VOUCHED.td`)
  wait for a maintainer to apply `build-approved`; since #3943 (2026-11-29) the label is cleared on
  every new commit or reopen, so each push needs a fresh approval. Push complete changes at once.
- PR CI runs build tooling from `master` and takes only `pkgbuilds/` from the PR; changes to
  `build/`, `bin/` or `helpers/` are proven locally (`bin/build --package <name>`) (`AGENTS.md`).
- Required checks: `result`, `self-tests`, `build-isolation` and `check-shadowed` (required since
  2026-11-28, `760c60fa`). Non-draft `pkgbuilds/`-only PRs from collaborators, vouched authors and
  bots auto-merge and publish once green (`auto-merge-pr.yml`); ours are merged by a maintainer.
- Greptile's `.greptile/config.json` has repo-specific rules for kernels, boot chain and publishing
  (`c33445e9`, 2026-11-30).
- Local verification can be done with Podman/Docker or directly via Nix derivations in `nix-omarchy`.
