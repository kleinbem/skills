---
name: netbirdio-org
description: >-
  Organization skill for NetBird (netbirdio/* on GitHub: netbird, dashboard, docs, mobile
  clients, operator, Terraform provider, ...): discussion-first triage, the CLA, the ban on
  attribution trailers, security reporting, channels, and the repo table. Read after
  upstream-contributing, before the repository skill.
disable-model-invocation: true
---

# The NetBird organization (netbirdio)

Layer 2 of 3: read after `upstream-contributing`, before the repository skill; the repository
skill wins where they differ. Sources: netbirdio/netbird `CONTRIBUTING.md` (its "Other project
repositories" table covers the org), `AGENTS.md`, `SECURITY.md`, `SUPPORT.md`,
`CONTRIBUTOR_LICENSE_AGREEMENT.md`. The org has no `.github` repo. As of 2026-12-25.

NetBird GmbH (Berlin) builds a WireGuard-based overlay network with a hosted control plane
(NetBird Cloud) and a self-hostable one. The monorepo netbirdio/netbird holds the client, CLI,
management, signal, relay and proxy; the web dashboard, docs and mobile apps live in their own
repos. Fleet use: every kleinbem host runs the NetBird client against NetBird Cloud
(nix-config `modules/nixos/networking.nix`, `nix/infra/netbird` OpenTofu).

## 0. Org-wide hard rules

- **Discussion first.** Bug reports, regressions and feature ideas start as a GitHub Discussion
  in netbirdio/netbird (categories `issue-triage`, `ideas-feature-requests`, `q-a-support`).
  Issues are "maintainer-curated work items": the issue forms are maintainer-only
  (`[Validated]: ` titles, filed by DevRel, mostly `thomashacker`) and blank issues are off.
  Reports for other repos (dashboard, docs) start there too; DevRel routes them ("You do not
  need to know which repository", `SUPPORT.md`).
- **Ticket before PR.** "Every PR that changes behavior must link to an issue the NetBird team
  has agreed on. A PR that arrives without one may be closed." Only typos, broken links, doc
  corrections and one-line fixes that already have an issue skip it.
- **No attribution, anywhere.** `AGENTS.md`: "No `Co-Authored-By` or tool-attribution trailers
  in the PR description, and none in commits either." The repo's `commit-msg` hook rejects
  `Co-Authored-By`, `Claude-Session`, `Generated-By` and "Generated with/by <Tool>" lines, and a
  CodeRabbit pre-merge check (mode `error`) fails the PR on them. So: no `Co-Authored-By`, no
  "🤖 Generated with Claude Code" footer, no disclosure line (not required: "We have no policy
  for or against using an AI agent").
- **The author owns the change.** PRs that "read as unreviewed model output" or whose author
  "cannot answer questions about their own change" get closed (`CONTRIBUTING.md`, "When we
  close a PR"). Martin must be able to explain every line; the agent drafts, he reviews.
- **CLA**: NetBird GmbH's CLA, signed once through CLA assistant (`CLAassistant` comments on
  the first PR). No DCO sign-off.

## 1. Org-wide facts

- **Security:** never in public. Preferred: GitHub private vulnerability reporting on
  netbirdio/netbird (`/security/advisories/new`); else `security@netbird.io` (also for NetBird
  Cloud or hosted infrastructure). Only the latest release gets fixes. Martin sends it.
- **Evidence hygiene** (`SUPPORT.md`): strip setup keys, private keys, tokens, public IPs,
  internal hostnames. `netbird debug bundle` anonymizes "most identifying details" but is "not
  a guarantee"; `-U` uploads it and returns a key to paste instead of an attachment. Our mesh
  IPs (`100.117.x.x`) and `*.netbird.cloud` names count as identifying.
- **Channels:** Discussions (the record), Discord (`docs.netbird.io/discord-url`), forum
  `forum.netbird.io` (release topics, community support). Meta discussions:
  netbirdio/netbird#6074 ("Moving to a discussion-first approach"), #6075.
- **Releases:** client and management ship together from netbirdio/netbird, about one a week
  (0.85.0 on 2026-12-07, 0.85.2 on 2026-12-17, 0.86.0 on 2026-12-24); the dashboard has its
  own version line (VNC viewer needed Dashboard 2.100.0).
- **Core team** (merged the 102 PRs of 2026-12-02 to 2026-12-25, most active first):
  `lixmal`, `mlsmaycon`, `pappz`, `riccardomanfrin`, `pascal-fischer`, `dmitri-netbird`,
  `theodorsm`, `braginini`, `jnfrati`, `TechHutTV`, `bcmmbaga`, `bison`, `heisbrot`. DevRel
  validation: `thomashacker`.

## 2. Repositories

| Repo | Repository skill | Notes |
|---|---|---|
| netbirdio/netbird | `netbird-contributing` | Go monorepo: client, CLI, management, signal, relay, proxy, desktop UI |
| netbirdio/dashboard | none yet | web admin UI (React), incl. the VNC/RDP/SSH browser viewers; has its own `AGENTS.md` |
| netbirdio/docs | none yet | docs.netbird.io; user-facing netbird PRs need a docs PR here |
| netbirdio/terraform-provider-netbird | none yet | used by `nix/infra/netbird` |
| netbirdio/android-client, ios-client | none yet | mobile apps; the fleet's phones run the Android client |
