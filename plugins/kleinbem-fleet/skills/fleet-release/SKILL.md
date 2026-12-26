---
name: fleet-release
description: >-
  Cut a versioned release for a kleinbem repository — verify main is green,
  review PRs since the last tag, draft CHANGELOG.md notes, push signed tags
  (plus optional moving major tag), and verify the GitHub release. Only run
  when explicitly asked to release.
disable-model-invocation: true
---
# Releasing a fleet repository

**Release only when Martin explicitly asks.** Never push tags or publish
releases from an unattended run. Adapted from ArjanCodes/agent-baseline (MIT)
for signed tags and `kleinbem` repo conventions.

## 1. Inspect changes since last tag

From the repository root (on clean `main` synced with `origin`):

```bash
~/.agents/skills/fleet-release/scripts/release.sh prs [--repo <owner/repo>]
```

This checks that `main` is clean, matches `origin/main`, and its latest CI runs
succeeded, then lists merged PRs since the last `v*` tag.

- **SemVer:**
  - `>= 1.0.0`: **major** for breaking changes, **minor** for new features or
    user-visible behavior changes, **patch** for fixes and upkeep.
  - `< 1.0.0`: **minor** for new features/behavior changes, **patch** for fixes.
- If no merged PR changes anything users notice (only CI/chores/docs), tell
  Martin and do not release unless he confirms.

## 2. Sync versions & draft release notes

- If the repo tracks synced version manifests (e.g. `layerstream-plugin`'s 7
  manifests via `cargo xtask bump X.Y.Z` + `cargo xtask check-versions`), bump
  them in a PR first and merge it to `main`.
- If the repo maintains `CHANGELOG.md`, add a section at the top:
  ```markdown
  ## X.Y.Z — YYYY-MM-DD

  - **Feature headline:** short user-facing description of what users can do now.
  - Small fixes grouped on one line.

  Also includes smaller <style/performance/security/build> improvements.
  ```
  - Write for users, not contributors (omit chores, refactors, CI noise).
  - Show Martin the notes, then merge them in a `Release notes for X.Y.Z` PR
    in its own `jj` workspace.

## 3. Tag and verify

Once `main` has the merged version/changelog PR and green CI, and Martin says
to tag:

```bash
~/.agents/skills/fleet-release/scripts/release.sh tag <X.Y.Z> \
  [--workflow <release.yaml>] \
  [--major-tag v1] \
  [--no-changelog]
```

- Creates a **signed annotated tag** `v<X.Y.Z>` (`git tag -s`), pushes it via
  the oauth-free `gh` credential helper, and optionally force-updates a moving
  major tag (`--major-tag v1`, used by `kleinbem/actions`).
- When `--workflow <file>` is given, waits for the triggered workflow run,
  verifies the GitHub release is not a draft, checks that the changelog lead
  appears in the release body (unless `--no-changelog`), and lists published
  assets.

## 4. Rollback on failure

If tagging or publishing fails **before anyone has downloaded the release**,
fix the cause in a PR, run:

```bash
~/.agents/skills/fleet-release/scripts/release.sh undo <X.Y.Z>
```

and tag again. If users may already have fetched `v<X.Y.Z>`, never reuse the
version number — release the next patch version instead.
