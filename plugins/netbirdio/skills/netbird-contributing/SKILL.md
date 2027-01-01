---
name: netbird-contributing
description: Use when preparing a discussion, issue or PR for netbirdio/netbird (the NetBird Go monorepo; client, CLI, management, signal, relay, proxy), or when building or testing it on NixOS; covers discussion-first triage, the Issue Triage form, high-risk areas, the [tag] title check, the PR template's docs gate, the no-attribution hook, bots, and the outside-PR history.
disable-model-invocation: true
---

# netbirdio/netbird Contribution Workflow

Layer 3 of 3: read `upstream-contributing` and `netbirdio-org` first (as files,
`~/.agents/skills/<name>/SKILL.md`). This skill holds only what is specific to netbird and wins
where they differ.

Sources of truth: `CONTRIBUTING.md`, `AGENTS.md` (`CLAUDE.md` points to it; read it fully, it
has the code rules), `SUPPORT.md`, `.github/pull_request_template.md`,
`.github/DISCUSSION_TEMPLATE/issue-triage.yml`, `.github/workflows/` (`pr-title-check.yml`,
`docs-ack.yml`, `golang-test-*.yml`, `golangci-lint.yml`), `.githooks/`, `.coderabbit.yaml`,
`Makefile`. Summary as of 2027-01-01.

BSD-3 (client) and AGPL-3 (management, signal, relay, proxy), about 32k stars, 202 open fork PRs
(oldest 2025-06-09). Fast-moving: the core team (see `netbirdio-org`) merges its own PRs daily;
outside PRs are a small minority.

## 0. Hard rules that decide the agent's role

- **AI use is allowed with no disclosure** (`CONTRIBUTING.md`, "Using AI coding agents"). The
  agent drafts discussions, code and PR texts; Martin reviews everything and must be able to
  answer review questions himself.
- **No attribution trailers or footers** in commits or the PR body (org skill). Our default
  `Co-Authored-By: Claude …` and "🤖 Generated with Claude Code" lines must not appear: the
  `commit-msg` hook and a CodeRabbit `error` check reject them.
- **`AGENTS.md` "STOP and ask the user before"** applies to us as written: a PR beyond a trivial
  fix without an agreed ticket; any high-risk design; store migrations; generated files;
  dependency changes; weakening a security control; force-pushing a branch under review.
- **Bugs start as an Issue Triage discussion**, never an issue (issue forms are
  maintainer-only). A PR only after DevRel turns it into a `[Validated]` issue or a maintainer
  agrees the approach in the thread.
- **High-risk areas need the design agreed before code** (`CONTRIBUTING.md`): public API and
  OpenAPI, gRPC protos, behaviour existing deployments would notice, peer connectivity, client
  system integration (routing, firewall, DNS, interface), auth, **CLI / service flags, config
  file format, daemon IPC**, store schema, any new feature.

## 1. Before starting

- Search Discussions as well as issues and PRs; `gh search` misses Discussions:
  `gh api graphql -f query='{search(type:DISCUSSION, query:"repo:netbirdio/netbird <terms>", first:20){nodes{... on Discussion{number title url}}}}'`.
  If one exists, add details there instead of a new post (`SUPPORT.md`).
- **The Issue Triage form** (`.github/DISCUSSION_TEMPLATE/issue-triage.yml`): four required
  ticks (searched; product bug, not config; **"I can reproduce this issue"**; sanitized), then
  Affected area, Deployment type, OS, `netbird version`, "Did this work before?", Summary,
  Current/Expected behavior, Steps to reproduce, Environment, Logs, Related, Impact. Tick
  "reproduce" only after a real run on the built binary.
- Reports are titled as a plain statement of the symptom, often with the version
  (`0.84.0: no routes for policies whose destination group …`, netbirdio/netbird#8786).
- Pick the component: the VNC/RDP/SSH browser viewers are netbirdio/dashboard, the embedded
  servers are here (`client/vnc/`, `client/ssh/`).

## 2. Designing the change

- `AGENTS.md` is the style guide and reviewers cite it: `netip.Addr` (and `Unmap()`), typed
  string IDs, errors wrapped without "failed to", no log-and-return, fail closed on security
  checks, idempotent `Stop`, no "WireGuard" in identifiers for generic overlay code, IPv6 soft.
- Comments: why, not what; about 90 characters per line and 250 per comment; never mention the
  PR or task in a comment.
- The client runs as root: daemon RPC input is untrusted; cross-platform files need a
  build-tagged counterpart (Linux, macOS, Windows, FreeBSD, Android, iOS).
- Generated code (`*.pb.go`, `*.gen.go`, mocks) only through the matching `generate.sh`.
- User-facing changes need a netbirdio/docs PR linked from the PR body.
- Size: under about 400 hand-written lines and 20 files; past 1000 or 50 expect a split request.

## 3. Building and validating on NixOS

- `go.mod` on `main`: `go 1.27.0`, `toolchain go1.27.4` since netbirdio/netbird#8838 (2026-12-30);
  releases up to 0.86.1 have `go 1.26.0`, `toolchain go1.26.10`. nixpkgs' Go 1.27.4 builds both
  (nixpkgs' 0.84.1 client is built with it, 2026-12-02); `GOTOOLCHAIN=local` stops a toolchain download.
  Client only: `nix shell nixpkgs#go -c bash -c 'cd client && CGO_ENABLED=0 GOTOOLCHAIN=local go build .'`.
- `make test-unit` needs `client/ui/frontend/dist` (pnpm + Wails 3); for client-only work run
  the package tests with the unit suite's tag: `go test -tags devcert -race ./client/<pkg>/...`.
- `make lint` (diff vs `origin/main`) and `make lint-all` (CI): `nix shell nixpkgs#golangci-lint`,
  version per `golangci-lint.yml`. Privileged tests only through `make test-privileged` (Docker).
- "If you can't run it, you can't submit it." Run the client in a disposable VM or a test host
  with LAN/console access, never the only path to a fleet host; `netbird down` after every run.
  A fleet host already runs `netbird.service`: stop it (`systemctl stop netbird`) before a
  hand-run client, restart it after.
- nixpkgs' `netbird` (maintainers `saturn745`, `LoCrealloc`) is the downstream angle; its
  version and nix-config's override say what the fleet runs.

## 4. Commits

- Subject `[tag] Subject` like the PR title, short; body why before what, no file lists.
- No trailers (section 0). Run `make setup-hooks` in the clone so the hooks enforce it; jj
  bypasses git hooks, so check `jj log` descriptions by hand before pushing.
- Review fixes as new commits; never force-push a branch under review (squash merge).

## 5. Pull request

- Title `[tag] Subject`, tags only from `allowedTags` in `pr-title-check.yml` (2027-01-01:
  `management client android ios signal proxy relay misc infrastructure self-hosted doc`;
  reread before choosing), comma-separated for several: `[client,ios] …`.
- Keep the template (`.github/pull_request_template.md`): "Describe your changes", the linked
  issue or validated discussion, the checklist ("ran and tested locally", "single purpose",
  "trivial fix OR agreed issue"), the CLA line, and **exactly one** Documentation box. The
  `docs-ack` workflow fails without that box or, when "added" is ticked, a
  `https://github.com/netbirdio/docs/pull/N` link.
- Body under 1000 words, why before what, no file walkthrough, no closing summary.

## 6. CI and bots

- Per component: Go tests on Linux, Darwin, Windows, FreeBSD, Android, iOS, Red Hat, Windows
  installer; `check-title`, `codespell`, `codecov/patch` and `project`; SonarCloud and Snyk as
  app checks. "We do not start reviewing while CI is red."
- CodeRabbit (`chill`, auto on non-draft PRs, TS/JS/SVG filtered): answer every thread, push
  back on wrong ones, treat security findings as real until disproved; never resolve unanswered.
- `cubic-dev-ai` reviews fork PRs too; the Claude review is off for forks until a maintainer
  comments `@claude review` (netbirdio/netbird#8717, #8845, #8970).
- Never edit workflows, thresholds or scanner config to pass a check.

## 7. What the history shows

As of 2027-01-01 (section 3 commands of `contribution-skill-authoring`, last 300 merged):
- 5 fork PRs merged out of 300, in 5 to 360 hours (median 29 h): small fixes with a
  clear scope, e.g. netbirdio/netbird#8970 (nameserver limit, 5 h), #8359 (relay Host header,
  29 h), #8717 (macOS loopback, 360 h).
- 28 fork PRs closed unmerged since 2026-12-02, 24 of them from two authors: `cayde-6`'s test
  and route fixes, two overtaken by a core-team fix (netbirdio/netbird#8400, #8401 → #8809),
  and `MichaelUray`'s stacked connection-mode series, withdrawn after seven months for the
  core team's own setting (#6081 to #6084 → #8708). The newest went the same way within a
  day ("we will fix it on #9128", #9118).
- Issue Triage discussions get a first reply in hours to days, often from other users; most
  carry no label. DevRel files validated ones as `[Validated]: …` issues
  (netbirdio/netbird#8794, #8797) and labels the thread (`reproduced`, `status: engineering`).

## 8. Our setup and current threads

- No clone or fork yet: clone to `~/Develop/github.com/netbirdio/netbird` (jj colocated,
  `origin` upstream), fork `kleinbem/netbird` when a PR needs one.
- Fleet: every host runs the client against NetBird Cloud; mac-mini enables the embedded VNC
  server (`my.services.netbird.vnc`, nix-config `modules/nixos/networking.nix`).
- **VNC "New desktop" PATH:** `buildUserEnv()` (`client/vnc/server/virtual_x11.go`, still so
  on `main` on 2027-01-01) hardcodes `PATH=/usr/local/sbin:…:/bin`, so `dbus-launch` finds no
  session command on NixOS. nix-config patches it (tracking: kleinbem/nix-config#1013); the Issue Triage discussion is
  drafted in `~/.cache/netbird-vnc-path-discussion.md`, waiting for a reproduction.

## Review checklist

- A behaviour change links an agreed issue or validated discussion; a high-risk area had its
  design agreed first (section 0, `CONTRIBUTING.md` "High-risk areas").
- No `Co-Authored-By`, `Generated with/by` or other attribution in any commit or the PR body
  (section 0, `.githooks/commit-msg`, `.coderabbit.yaml`).
- Title tag is in `allowedTags` of `pr-title-check.yml`; commit subjects use the same form
  (sections 4, 5).
- Template kept; exactly one Documentation box ticked, with a netbirdio/docs PR link when docs
  were added (section 5, `docs-ack.yml`).
- The change was run on a built client, with the commands and OS recorded; a bug fix has a
  test that fails without it (`CONTRIBUTING.md` "Run it locally").
- Code follows `AGENTS.md`: typed IDs, `netip.Addr`, error wrapping, fail-closed checks,
  comment budget, platform counterparts (section 2).
- Under about 400 hand-written lines, one purpose (section 2).
