---
name: outfoxxed-org
description: >-
  Organization skill for outfoxxed (Quickshell desktop shell toolkit for QtQuick/Wayland): primary repositories, channels, issue tracker mirror, and licensing.
disable-model-invocation: true
---

# The outfoxxed organization

Layer 2 of 3: read after `upstream-contributing`, before repository skills (`quickshell-contributing`).
The repository skill wins where they differ.

Sources of truth: `git.outfoxxed.me`, `quickshell-mirror/quickshell` on GitHub. As of 2027-01-01.

## 0. Org-wide facts

- **Primary Repository:** `README.md` lists two hosts: outfoxxed's own forge at
  `https://git.outfoxxed.me/quickshell/quickshell` and `https://github.com/quickshell-mirror/quickshell`.
  PRs and issues are on GitHub (92 open PRs); the forge showed no pull requests when fetched on
  2027-01-01.
- **Licensing:** LGPL-3.0 (`README.md`: "Licensed under the GNU LGPL 3"; contributions are licensed the same).
- **Channels:** GitHub issues/PRs on `quickshell-mirror/quickshell`; for development help the Matrix room
  `#quickshell-development:outfoxxed.me` and the bridged Discord (`HACKING.md`).
- **Maintainer:** outfoxxed merged all of the last 40 merged PRs. No upstream commit since 2026-10-22;
  since 2026-10 outfoxxed also lands same-repo PRs in omacom (omacom/omarchy#20404, omacom/omarchy-pkgs#7344).

## 1. Repositories

| Repo | Repository skill | Notes |
|---|---|---|
| quickshell-mirror/quickshell | `quickshell-contributing` | Flexible toolkit for making desktop shells with QtQuick |
