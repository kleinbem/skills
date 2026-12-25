---
name: alsa-project-org
description: >-
  Organization skill for alsa-project (Advanced Linux Sound Architecture: alsa-lib, alsa-utils, alsa-ucm-conf): security, PR workflow, licensing, and repository table.
disable-model-invocation: true
---

# The alsa-project organization

Layer 2 of 3: read after `upstream-contributing`, before repository skills (`alsa-ucm-conf-contributing`).
The repository skill wins where they differ.

Sources of truth: `alsa-project/alsa-ucm-conf` repository history, workflows and PR review threads. As of 2026-12-25.

## 0. Org-wide hard rules

- **AI Policy:** No explicit ban on AI assistance; contributions must be verified on hardware or against
  ALSA parser rules (`alsaucm -c ... reload`). No disclosure required, so none is added.
  Keep comments and reports short and in Martin's words: perexg asked for "the AI comments" to be squashed
  "to something simple" (alsa-ucm-conf#826, 2026-12-17) and answered a long file-by-file analysis with
  "Don't do this. It eats our time. … Describe your problem with your words." (alsa-ucm-conf#936, 2026-12-01).
- **Licensing:** BSD-3-Clause for `alsa-ucm-conf`.
- **Commits:** Conventional ALSA commit titles: `ucm2: <subsystem>: <device>: <imperative summary>`.
  Signed-off-by (DCO) is customary in ALSA kernel/userspace projects; the org's shared
  `alsa-project/github-workflows` `sob-validator.yml` checks it on PRs (called from alsa-ucm-conf's
  `pr-validation.yml`).

## 1. Org-wide facts

- **Channels:** GitHub Pull Requests and Issues, plus the `alsa-devel@alsa-project.org` mailing list.
- **Maintainers:** Jaroslav Kysela (`perexg`) reviews PRs and lands them by hand in batches: he applies the
  commits to `master`, adds `Closes: <PR link>` and closes the PR. An accepted PR shows as closed, not merged:
  look for its commits on `master` (alsa-lib#547-#552, alsa-utils#329, #330 and #337, alsa-ucm-conf#879).

## 2. Repositories

| Repo | Repository skill | Notes |
|---|---|---|
| alsa-project/alsa-ucm-conf | `alsa-ucm-conf-contributing` | ALSA Use Case Manager configuration files (ucm2) |
| alsa-project/alsa-lib | none yet | ALSA userspace library |
| alsa-project/alsa-utils | none yet | Command-line audio utilities (alsamixer, aplay, amixer) |
