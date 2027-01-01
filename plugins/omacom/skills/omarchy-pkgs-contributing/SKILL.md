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
`docs/rebuild-triggers.md`, `docs/kernel-modules.md`, `tests/pinned-sources.sh`, `tests/pgp-keys-vendored.sh`,
`.github/VOUCHED.td`, `.greptile/config.json`,
`.github/workflows/{build-pr.yml,test.yml,approve-pr.yml,auto-merge-pr.yml,check-shadowed.yml}`.
Summary as of 2027-01-01 (`AGENTS.md` was rewritten on 2026-12-02, 856811a).

## 0. Hard rules that decide the agent's role

- **AI Policy:** no written policy; AI-assisted contributions are reviewed normally. No disclosure
  (not required).
- **PR Titles:** Clear free-form description prefixed with the package name: `<package>: <summary>`
  (e.g., `quickshell: serialize OmarchyLoadPatch scanner access across QML threads`, #1667).
  Many titles now put the new version after the name (`omarchy-splashd (0.1.6-1): …`, #7344;
  `quickshell 0.3.2.r7.g2b4501a-19: …`, #7437).
- **Commits:** Conventional git commit messages; signed commits encouraged.
- **No unrequested third-party apps** (`AGENTS.md`).
- **Issue first for prebuilt kernel modules:** a new signed out-of-tree kernel module follows
  `docs/kernel-modules.md`, and a PR adding a prebuilt module needs a maintainer's approval on an
  issue before it is opened (`AGENTS.md`, 65ab3067, 2026-12-25).
- **Reviewers & Bots:** `Greptile Review` runs automatically on PRs. Maintainers review and approve.
  Since 2026-12-01: 2495 PRs merged (1866 by the sync bot), 200 closed unmerged. Of the last 200
  merged non-sync PRs (from 2026-12-17), 63 came from forks (median 4 h, longest 231 h); mergers
  dhh 81, emirb 37, birkskyum 23, maralcbr 21, kwilczynski 16.

## 1. Before starting

- Search open and closed issues and PRs: `gh search issues --repo omacom/omarchy-pkgs --include-prs <terms>`.
- Check open PRs touching the same package directory: `gh pr list --repo omacom/omarchy-pkgs --search "quickshell"`.
- Ensure changes maintain strict patch cleanliness: patches must apply with `--fuzz=0`.
- quickshell's load patch: our #2588 (drop `scanDir()`) was closed 2026-12-24 for #1667, which locks
  the scanner instead. Dropping the scan breaks the patch for external plugins. #1667 is open
  (2027-01-01); #4802 was closed for it on 2026-12-25.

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
  - Packages with `.omarchy/` tracking get new versions from Sync Upstream; don't hand-bump them
    (`AGENTS.md`).
  - Pinned sources only, no `$startdir`, no `epoch` without a reason; a package's own tests go in
    `pkgbuilds/<package>/test.sh` (`AGENTS.md`).
  - If a patch is modified or added, update the `sha256sums` or `b2sums` array in `PKGBUILD`.
  - Increment `pkgrel` by 1 when bumping packaging changes for the same upstream version; a recipe
    change without a `pkgver` or `pkgrel` bump doesn't rebuild (`AGENTS.md`). Another PR may take
    your `pkgrel` first, and then the build is skipped: merge `master` and go above it right before
    the merge (#2349, #2868, #3180, #6407).
  - Adding or changing a `pkgname`, `pkgbase`, `provides`, `replaces` or `arch` needs its line in
    `release/owners.json`: run `bin/release-owners <package>` on Arch and commit the result, never
    hand-edit it, never add an `approved` line yourself (`AGENTS.md`, #2590; `self-tests` fails
    otherwise). New packages often miss it (#2394, #2574).
  - Signing keys: no key fetching in builds or PKGBUILDs; every `validpgpkeys` fingerprint ships as
    `pkgbuilds/<package>/keys/pgp/<FINGERPRINT>.asc`, taken from the owner and checked
    (`AGENTS.md`, `tests/pgp-keys-vendored.sh`).

## 3. Verification & CI

- Run the fast checks first (`AGENTS.md`): `python3 tests/recipe-hygiene.py`,
  `tests/pinned-sources.sh`, `tests/package-metadata.sh`, `tests/pkgname-unique.sh`,
  `tests/pgp-keys-vendored.sh`.
- GitHub Actions (`build-pr.yml`) builds changed packages on `x86_64` and `aarch64` runner containers.
  Builds from new/unvouched contributors (not collaborators, not listed in `.github/VOUCHED.td`)
  wait for a maintainer to apply `build-approved`, which also releases GitHub's own approval hold.
  Since #3943 (2026-11-29) the label is cleared on every new commit or reopen, so each push needs a
  fresh approval. Push complete changes at once. Since #7284 (2026-12-31) the label doesn't
  release a PR that touches `.github/` or changes 300 or more files: a maintainer approves those
  runs by hand (`README.md`).
- PR CI runs build tooling from `master` and takes only `pkgbuilds/` from the PR; changes to
  `build/`, `bin/` or `helpers/` are proven locally (`bin/build --package <name>`) (`AGENTS.md`).
- Required checks: `result`, `self-tests`, `build-isolation` and `check-shadowed` (required since
  2026-11-28, `760c60fa`). Since #5239 (2026-12-09) only bot PRs auto-merge (`auto-merge-pr.yml`); a
  maintainer merges every human PR, vouched or not.
- Greptile's `.greptile/config.json` has repo-specific rules for kernels, boot chain and publishing
  (`c33445e9`, 2026-11-30).
- Local verification can be done with Podman/Docker or directly via Nix derivations in `nix-omarchy`.
