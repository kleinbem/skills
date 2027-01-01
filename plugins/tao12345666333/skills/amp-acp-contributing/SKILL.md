---
name: amp-acp-contributing
description: Use when preparing an issue or PR for tao12345666333/amp-acp (Agent Client Protocol adapter for the Amp coding agent; TypeScript built with Bun), or when building it with Nix; covers AGENTS.md (commands, docs update table), CI, the maintainer's style, the test suite's sandbox behaviour and the nixpkgs packaging angle.
disable-model-invocation: true
---

# tao12345666333/amp-acp Contribution Workflow

Layer 3 of 3: read `upstream-contributing` and `tao12345666333-org` first (as files,
`~/.agents/skills/<name>/SKILL.md`). This skill holds only what is specific to amp-acp and wins
where they differ.

Sources of truth in the repo: `AGENTS.md` (commands, architecture, code style, "Update Protocol"),
`README.md`, `docs/`, `.github/workflows/{ci,release}.yml`, `.github/dependabot.yml`, `.agents/setup`.
No `CONTRIBUTING.md`, no PR or issue templates, no `CODEOWNERS`, no `SECURITY.md`. As of 2027-01-01
(main `936e3b2`, release v0.15.0 of 2026-12-30).

Apache-2.0, about 120 stars, one maintainer (`@tao12345666333`, Jintao Zhang) who merges
everything; much of main comes from Amp agent sessions (`ampagent` commits) and Dependabot.
Releases come irregularly (v0.11.0 and v0.12.0 a day apart, v0.13.0 to v0.14.0 forty days, v0.15.0
five days later) and publish to npm.

## 0. Hard rules that decide the agent's role

- **No AI policy.** Nothing in the repo addresses AI use or attribution; the maintainer works with
  agents himself. So: the agent drafts, Martin reviews and posts; no disclosure (not required).
- **No issue-first rule.** Outside contributors open fix PRs directly (#97–#100); issues with a
  precise problem/cause analysis get thanked and an invitation to open the PR (#61).

## 1. Before starting

- Search issues and PRs, open and closed:
  `gh search issues --repo tao12345666333/amp-acp --include-prs <terms>`.
- Check the maintainer's own open issues: he files his plans as issues and lands them within days
  (#135 to #141, filed 2026-12-26, done in #143 and #147 to #151 by 2026-12-28). An outside draft
  for one of them was closed as superseded (#142 for #137).
- `AGENTS.md`'s "Update Protocol" table says which docs change with which kind of change
  (README for user-facing capability, the architecture list in `AGENTS.md`, `docs/mcp-passthrough.md`).
  Larger outside fixes also add their own `CHANGELOG.md` entry (#113, #128).

## 2. Designing the change

- Outside PRs that merged quickly share one shape: `## Problem`, then the change, with a
  deterministic fake-CLI test that reproduces the failure (#97: "A deterministic fake CLI
  reproduces this failure").
- Logging goes to `console.error` (stdout is the ACP stream); protocol errors throw
  `RequestError` from `@agentclientprotocol/sdk` (`AGENTS.md`, Code Style).

## 3. Building and validating on NixOS

- In `nix shell nixpkgs#bun`: `bun install --frozen-lockfile`, `bun run lint`, `bun test src/`,
  `bun run test:binary` (what `ci.yml` runs on ubuntu-latest). `test:e2e:live` needs an
  authenticated Amp CLI and spends Amp credits: only with Martin's OK.
- Test isolation (`AGENTS.md`, since #118): `test/preload.ts` points `AMP_ACP_STATE_DIR` at a temp
  dir (a test that overrides it restores the old value, not deletes it), and unit tests that build
  `AmpAcpAgent` inject `discoverModels` and `discoverPluginModes` so they never spawn the real `amp`.
- Timing: fake-CLI tests that wait a fixed delay can fail under CPU load while passing idle.
  Repeat a suspect test with `stress-ng --cpu 24` running before trusting it (v0.12.0's
  "delivers delayed initialization …" failed 5/25 that way; fixed in v0.13.0 by #105).

## 4. Commits and 5. Pull request

- Conventional Commits titles (`fix:`, `feat:`, `deps:`, `chore:`). Until #113 (2026-12-02) PRs
  landed as one commit with `(#N)` in the title; since 2026-12-23 they land as merge commits
  (#118 to #157), so every branch commit keeps its title and trailers (#127 kept
  `Co-Authored-By: Claude …`). Nothing checks the title: a fork PR with a plain-sentence title
  merged unchanged (#153). No template: `## Problem`, `## Change`, tests run.
- Voice and disclosure as in `upstream-contributing`.

## 6. CI and bots

- `ci.yml`: Bun setup, `bun install --frozen-lockfile`, lint, unit tests, binary/ACP end-to-end
  tests. `release.yml` publishes to npm (OIDC trusted publishing, `docs/npm-oidc-trusted-publishing.md`).
- Dependabot opens dependency PRs. No AI reviewer, no stale bot.

## 7. What the history shows

Merge times of fork PRs in hours (last 40 merged, 2027-01-01):
2,2,2,2,2,9,14,14,14,14,35,38,121,140,237,306,306,306. The maintainer merges in bursts: on 2026-12-23
eight outside PRs landed, five after 6 to 13 days (#118 to #121, #124), three after two hours
(#125 to #127); on 2026-12-28 three more after 14 hours (#144 to #146).
`gh pr list -R tao12345666333/amp-acp --state merged --limit 40 --json createdAt,mergedAt,isCrossRepository --jq '[.[] | select(.isCrossRepository) | (((.mergedAt|fromdate) - (.createdAt|fromdate))/3600|floor)] | sort | join(",")'`
Closed unmerged outside PRs are few and were superseded by maintainer work (#72, #73, #79, #103,
#142). Every outside PR since 2026-11-11 merged (#105, #106, #113, #118 to #121, #124 to #128,
#144 to #146, #153), features included, except the draft #142.
The maintainer runs the build in real clients (T3 Code, Zed, Lody) before merging and posts the
results (#113, #128, #145, #146, #153); findings come as `[P2]`/`[P3]` with the race or stale state behind them (#113), non-blocking
ones are left as follow-ups (#128).

## 8. Our setup and current threads

- Clone: `~/.cache/acp-bridges/amp-acp` (read-only reference; make a jj clone under
  `~/Develop/github.com/tao12345666333/amp-acp` with a `fork` remote before the first PR).
- nixpkgs: `amp-acp` (NixOS/nixpkgs#584499, ours, still open at 0.13.0 on 2027-01-01, upstream is at 0.15.0): bundled `@ampcode/cli` binaries
  removed, `AMP_CLI_PATH` defaults to nixpkgs' `amp-cli`; since 0.13.0 no test is skipped.
- Berd (block/berd) offers Amp through `amp-acp`; Berd's install recipe is `npm install -g amp-acp`.

## Review checklist

- The change follows the "Update Protocol" doc table (`AGENTS.md`).
- A fix comes with a deterministic fake-CLI test that fails without it (section 2).
- `bun run lint`, `bun test src/` and `bun run test:binary` pass locally; new unit tests stay out of
  the real state dir and never spawn `amp` (section 3).
- Conventional Commits title; body states Problem and Change (section 4).
