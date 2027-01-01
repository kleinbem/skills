---
name: comin-contributing
description: Use when preparing an issue or PR for nlewo/comin (GitOps deployment for NixOS and nix-darwin, written in Go), or when building and testing it with Nix; covers the maintainer's stance on SSH signature code and go-git bumps, CI (go test, nix flake check), vendorHash, commit and PR style, and how fork PRs fare.
disable-model-invocation: true
---

# nlewo/comin Contribution Workflow

Layer 3 of 3: read `upstream-contributing` and `nlewo-org` first (as files,
`~/.agents/skills/<name>/SKILL.md`). This skill holds only what is specific to comin and wins
where they differ.

Sources of truth in the repo: `readme.md`, `docs/contribute.md` (only how to run comin locally),
`docs/{design,howtos,features,release-notes}.md`, `.github/workflows/{go,nix}.yml`, `flake.nix`,
`nix/{package,go-test,lint}.nix`. No `CONTRIBUTING.md`, no `AGENTS.md`, no PR or issue
templates, no `CODEOWNERS`, no Dependabot or Renovate. As of 2027-01-01 (main `6296251`, latest
release v0.15.0 of 2026-12-15).

MIT, about 1300 stars, one maintainer (`@nlewo`, Antoine Eiche) who reviews and merges
everything, with limited bandwidth: he closes stale PRs to clean his backlog (#221) and says so
when he can't review (#216, #231).

## 0. Hard rules that decide the agent's role

- **No AI policy.** Nothing in the repo addresses AI use or attribution. A Claude-generated PR
  (#147, "Claude/add system manager guide") got a friendly "looks like claude took some unwanted
  initiatives": keep agent output tight and in scope. The agent drafts, Martin reviews and posts;
  no disclosure (not required).
- **No issue-first rule.** Outside contributors open PRs directly; most merged fixes had no issue.
- **SSH signature code:** the maintainer doesn't want to maintain SSH signature verification in
  comin. He waits for go-git's verifier plugins (go-git/x#13, still open 2027-01-01, built on
  go-git/go-git#2235) to replace comin's own code, and left #216 (jj `change-id` fix in comin's
  code) unreviewed for that reason; it was closed 2026-12-08 ("Fixed by #249"). He said: "Once
  supported by go-git, i will however have no issue at all in bumping our go-git version". So
  signature fixes go through go-git, and a go-git bump is welcome. #264 (open, no answer by
  2027-01-01) moves the check to OpenSSH through `git verify-commit` instead.

## 1. Before starting

- Search open PRs too: 27 are open, some old (#35, #41 from 2024). An existing PR for the
  same fix exists more often than not (#216 for jj signatures).
  `gh search issues --repo nlewo/comin --include-prs <terms>`.
- Check the maintainer's own open branches (`gh pr list -R nlewo/comin --author nlewo`): he
  refactors core parts (fetcher, builder, deployer) in long-running PRs.

## 2. Designing the change

- Go code in `internal/` (`repository`, `builder`, `deployer`, `manager`, `fetcher`, ...),
  public API in `pkg/` (protobuf, client, tui), CLI in `cmd/`, Nix modules in `nix/module.nix` and
  `nix/darwin-module.nix`, packages in `nix/overlay/` (since #214, 2026-12-22, the modules take the
  package from the overlay, which users add themselves).
- One fix per PR: he asks to split a PR with two (#231) or to move a part out (#199).
- A Nix module option change needs the generated docs: run
  `nix run .#generate-module-options` (CI's `module-options-doc` check compares
  `docs/generated-module-options.md`; commits "Regenerate options doc").
- User-visible features get a line in `docs/release-notes.md` (Keep a Changelog format) at
  release time; the maintainer writes it, contributors don't need to.
- Changing `go.mod`/`go.sum` changes `vendorHash` in `nix/package.nix`: update it in the same
  commit, or `nix flake check` fails.

## 3. Building and validating on NixOS

- `nix develop` has go, gopls, golangci-lint, protobuf. CI runs:
  - `go.yml`: `go build -v ./...` and `go test -race -v ./...` (Go 1.22 setup on ubuntu-latest).
  - `nix.yml`: `nix flake check` (package build, `golangci-lint` via `nix/lint.nix`, nixfmt via
    treefmt, module options doc).
- Run both locally before a PR: `go test -race ./...` in `nix develop`, then `nix flake check`.
- Several tests (deployer, manager) read state from `EventuallyWithT` without locks. testify v1.11
  runs that condition in its own goroutine, so they fail under `-race`; go-git v5.19+ requires
  testify v1.11, which is why #241 stopped at go-git v5.18.0. Compare any failure with `main`.
- `nix/go-test.nix` runs the Go tests in the Nix sandbox (`doCheck`); it is not in `checks`.
- Test against our hosts: point nix-config's `comin` input at the branch
  (`--override-input comin path:../../nlewo/comin`) and build a host's toplevel.

## 4. Commits and 5. Pull request

- Mostly merge commits ("Merge pull request #N from ..."), so each commit lands as written; an
  occasional PR is squashed (#242, 2026-11-28).
- Subject: `<component>: <lowercase imperative>` (`builder: report failed builds as failed to
  the post-build command`, `nix: write ...`, `repository: fix ...`); plain sentences also appear
  (`Add default NixOS module`). No Conventional Commits types needed.
- No template. Bodies that merged fast: Problem (how it happens, expected vs actual), Cause,
  Fix, how it was tested (#233, merged in 4 h).

## 6. CI and bots

- Checks on PRs: `build` (go.yml) and `tests` (nix.yml), both GitHub Actions; fork runs wait for
  the maintainer's approval (#239, #243). No branch protection rules visible, no AI reviewer, no stale bot.

## 7. What the history shows

- Merge times of fork PRs (last 40 merged, 2027-01-01), hours: 1, 2, 4, 4, 14, 15, 24, 40, 40,
  49, 66, 67, 71, 89, 104, 137, 141, 142, 170, 217, 538, 617, 658, 877, 1457 (median 71). Small
  fixes land in days, features and Darwin changes in weeks (#243, #232, #214).
  `gh pr list -R nlewo/comin --state merged --limit 40 --json createdAt,mergedAt,isCrossRepository --jq '[.[] | select(.isCrossRepository) | (((.mergedAt|fromdate) - (.createdAt|fromdate))/3600|floor)] | sort | join(",")'`
- Closed unmerged fork PRs are rare: #221 (backlog cleanup, reopen offered), #147 (agent PR),
  #219 (withdrawn after his review: a failed deployment needs a retry mechanism, not a redeploy),
  #246 (withdrawn by the author). Of two PRs for the same bug he closes one in favor of the one
  he prefers, an older fork PR or his own (#271 for #236, #256 for #257).
- Review comments are few and concrete: races, shared helpers (#243), state semantics (#250, #269),
  "could be moved out of this PR to not block it" (#199).
- Dependency bumps are rare and manual (go.mod history: Go 1.24 in 2025-11, go-git at v5.11.0
  from 2023 until our #241 moved it to v5.18.0, merged 2026-11-29 about four days after it was
  ready; `git log origin/main --since=2026-11-24 --first-parent`).

## 8. Our setup and current threads

- Fleet: comin deploys nasbook, mac-mini, hass-pi, core-pi and orin-nano from nix-config's
  `production` branch; signature check via `sshAllowedSignersPath`.
- Fixed in v0.15.0 (2026-12-15): comin rejected commits made by jj, because go-git v5.11.0 dropped
  the `change-id` header when re-encoding the commit for verification (go-git/go-git#1578). It
  affected our `testing-<host>` canaries; production commits are GitHub squashes without
  `change-id`. Ours, #241 (go-git v5.18.0, `d57893d`), fixed it without new signature code; its SSH
  fetch regression on hosts that pin only GitHub's ed25519 host key (#248) is fixed by #249, also in
  v0.15.0. nix-config locks `6296251` (2026-12-31), which has both.
- The v0.15.0 tag reports 0.14.0 (`version` in `nix/package.nix`); #265 (merged 2026-12-26) set
  it to 0.15.0 on main.
- Since #214 (2026-12-22, breaking, unreleased) the host config needs
  `nixpkgs.overlays = [ comin.overlays.default ];`. #279 (open, 2026-12-30) redoes #214
  "without breaking changes"; it is under discussion.
- Since #257 (2026-12-28, breaking, unreleased) `unix_socket_group` of the gRPC socket defaults
  to `""` (no group change) instead of `"users"`: set it where a user other than root talks to
  the agent (`docs/release-notes.md`). Our lock has it.
- Our #243 (`comin confirmation accept --for`) merged 2026-12-21, not released yet. Martin offered
  there to try the maintainer's planned `on-calendar` confirmation mode next.
- Clone at `~/Develop/github.com/nlewo/comin` with jj, remotes `origin` and `fork`
  (`kleinbem/comin`); one workspace per PR branch in `comin.ws/`.

## Review checklist

- Search checked open PRs for the same change (e.g. #216 for jj signatures); the PR text links any related ones (section 1).
- `vendorHash` in `nix/package.nix` matches the new `go.sum` (section 2).
- `go test -race ./...` and `nix flake check` pass on the head (section 3).
- Module option changes come with regenerated `docs/generated-module-options.md` (section 2).
- Subject `<component>: ...`, body with problem, cause, fix and tests (section 4).
- The change doesn't add SSH-signature code to comin (section 0).
