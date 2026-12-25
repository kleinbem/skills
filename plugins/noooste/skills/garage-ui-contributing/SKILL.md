---
name: garage-ui-contributing
description: Use when preparing an issue or PR for Noooste/garage-ui (web UI for Garage object storage clusters; Go backend + React/Vite frontend), or when building it with Nix; covers CONTRIBUTING.md (Conventional Commits PR titles, squash merge), the CI and coverage gate, the maintainer's review style, and the nixpkgs packaging angle.
disable-model-invocation: true
---

# Noooste/garage-ui Contribution Workflow

Layer 3 of 3: read `upstream-contributing` and `noooste-org` first (as files,
`~/.agents/skills/<name>/SKILL.md`). This skill holds only what is specific to garage-ui and wins
where they differ, except for the shared AI-use and human-authority rules in `upstream-contributing`.

Sources of truth in the repo: `CONTRIBUTING.md`, `AGENTS.md`, `README.md`, `docs/{access-control,garage-setup}.md`,
`config.example.yaml`, `.github/workflows/{test,frontend-test,pr-title,nix,build,release-please,chart-release}.yml`,
`scripts/coverage-gate.sh`, `Makefile`, `Dockerfile`, `flake.nix`, `nix/{package,module}.nix`. No PR or
issue templates, no `CODEOWNERS`, no `SECURITY.md`. Summary as of 2026-12-25.

MIT, about 330 stars, one maintainer (`@Noooste`) who merges everything; Dependabot and a
release-please bot open the rest. Releases come every few weeks (0.14.0 2026-10-14, 0.15.0
2026-12-08, 0.15.1 2026-12-24) and ship as a Docker image (docker.io) and a Helm chart; there are no release binaries.

## 0. Hard rules that decide the agent's role

- **No AI policy.** `AGENTS.md` (added 2026-11-28, 0779b3a) is build and architecture guidance
  "for coding agents (Claude Code and others)", but nothing in the repo addresses AI disclosure or
  agent attribution, and no merged PR mentions it. By default, the agent drafts and Martin reviews
  and posts (post directly only when Martin explicitly asks). Commit trailers don't matter
  (squash merge, below); no disclosure (not required).
- **Legal notice** (`CONTRIBUTING.md`): "you must agree that you have authored 100% of the content,
  that you have the necessary rights to the content and that the content you contribute may be
  provided under the project licence." No CLA or sign-off check enforces it.
- **Issues first for features.** Enhancements are "tracked as GitHub issues"; describe current vs.
  expected behaviour and "why this enhancement would be useful to most Garage UI users".
  Small fixes go straight to a PR without an issue (#112, #116).

## 1. Before starting

- Search issues and PRs, open and closed: `gh search issues --repo Noooste/garage-ui --include-prs <terms>`.
  The maintainer often fixes a reported bug on `main` within a day and closes duplicate PRs
  (#131 closed: "7da65bc on main already fixes #127").
- Read the maintainer's earlier decisions on the topic:
  - #127: a `-frontendpath` CLI flag was declined because "`GARAGE_UI_SERVER_FRONTEND_PATH`
    already covers the same result". A request that looks like it needs a new option should first
    explain why the env var or config key doesn't cover it.
  - #107: "I agree for the runtime over build time": one published image must work for every
    deployment, so settings are runtime config, not build flags.
- For anything beyond a small fix, sketch the design in the issue and offer the PR; the
  maintainer answers with concrete design notes and "Happy to see your PR" (#107, #33). Then
  build exactly that shape.
- No issue template: plain issue with current behaviour, expected behaviour, reproduction, and the
  version and deploy mode (Docker, Helm, or built from source / Nix).

## 2. Designing the change

- Backend: Go, `backend/` (Fiber, viper config in `internal/config/config.go`; every key has a
  `GARAGE_UI_*` env var, and env vars override the config file). Frontend: React + Vite,
  `frontend/`.
- New config keys follow the existing pattern: struct field with `mapstructure` tag, default in
  `config.go`, `viper.BindEnv`, an entry in `config.example.yaml`, and, "all updated together",
  `helm/garage-ui/values.yaml` and `templates/configmap.yaml` (#107). Normalize values in config
  validation (#107: base path slashes). `AGENTS.md` adds: the README config section and
  `helm/garage-ui/README.md` document the same options and must stay in sync.
- `AGENTS.md` rules: every `/api/v1` route declares `az.Require(...)` in `routes.go` (the server
  refuses to boot otherwise; permission names only in `authz/vocabulary.go`); no hardcoded absolute
  `/api` or `/assets` URLs in the frontend, redirects and cookies go through the base path helpers;
  reuse `src/components/ui/` primitives; never edit `CHANGELOG.md` or the version manifests
  (release-please owns them).
- The Swagger `docs` package is generated (`swag init` in `backend/`), not checked in; `go build`
  fails in a fresh clone until it runs. `make docs` is broken (`AGENTS.md`); run `swag init`.
- Expect a security-minded review: the maintainer reproduces edge cases and posts them as
  `input -> output` with a suggested fix (#114: six findings incl. HTML injection, cookie path,
  route shadowing; #133: sort order vs. Garage's byte-order paging; #68: validate the prefix of an
  irreversible recursive delete).

## 3. Building and validating on NixOS

- Our nixpkgs package (NixOS/nixpkgs#580190, closed unmerged, section 8) builds the frontend with
  `buildNpmPackage` and the backend with `buildGoModule` (`modRoot = "backend"`, `swag init` in
  `postConfigure`). For a dev shell: `nix shell nixpkgs#go nixpkgs#go-swag nixpkgs#nodejs_22`.
- Since 2026-11-28 (2c47df2) upstream has its own `flake.nix`: `packages.default`, an overlay and
  `nixosModules.default` (`nix/module.nix`); `nix/package.nix` uses `importNpmLock` and a
  `vendorHash`, version read from `.release-please-manifest.json`. The `nix.yml` workflow runs
  `nix build -L .#default`, `nix flake check` and `nixfmt --check` on PRs touching `go.mod`/`go.sum`,
  `package*.json`, `flake.*` or `nix/**`: a `go.sum` change must update `vendorHash` (the failing
  log prints it). Run `nix build .#default` before such a PR.
- Backend CI (`test.yml`): `(cd backend && swag init && go test -race -count=1 -coverprofile=../coverage.out -coverpkg=./... ./...)`,
  then `bash scripts/coverage-gate.sh coverage.out`: total coverage >= 70% and >= 70% each for
  `internal/{auth,config,handlers,services}`. A backend change needs tests that keep those floors.
- Frontend CI (`frontend-test.yml`, Node 22): `npm run lint`, `npm run build`, `npm run coverage`.
  (`AGENTS.md` says Node 25+; CI still pins 22, so test with 22.)
- `tests/smoke` (build tag `smoke`) needs Docker Compose and a live Garage; not run here.
- Run a built binary for runtime claims: `/health` returns the version; a fake or local
  single-node Garage v2 (`garage_2`) is enough for the admin API.

## 4. Commits

- **PRs are squash-merged; only the PR title must follow Conventional Commits**, checked by the
  `pr-title` workflow (the subject starts with a letter and has no final period). Branch commits
  are free-form.
- Types: `feat`, `fix`, `feat!`, `perf`, `docs`, `refactor`, `chore`, `test`, `ci`, `build`.
  Scopes (optional, they route the version bump): `backend`, `frontend`, `helm`, `ci`, `deps`,
  `deps-dev` (2f93df2); `main` is reserved for release-please PRs (8bf23e6). Example: `feat(backend): add bucket quota enforcement`.

## 5. Pull request

- No template. Outside PRs that merged had: a summary of the change, `Closes #N`, and a test list
  with what was run (#133: "`npm run lint`, `npm run build` and `npm run coverage` pass on Node 22").
- Answer each review finding with the fix commit and how it was reproduced (#114, #133 did; both
  merged).

## 6. CI and bots

- Workflows on PRs: `test.yml` (backend tests + coverage gate, Codecov upload), `frontend-test.yml`,
  `pr-title.yml`, `nix.yml` (path-filtered, section 3). No branch protection on `main`; the
  maintainer merges by hand.
- Codecov posts a comment on fork PRs; it needs no answer.
- Dependabot (npm, Go) and `garage-ui-release-bot` (release-please) produce most PRs.

## 7. What the history shows

Measured 2026-11-01, merge times and PRs 2026-12-25 (`contribution-skill-authoring` section 3
commands):
- Fork PR merge times, hours, among the last 40 merged PRs: 5, 16, 86, 95, 136, 146, 258, 795.
  About half merge within a week. Command:
  `gh pr list -R Noooste/garage-ui --state merged --limit 40 --json createdAt,mergedAt,isCrossRepository --jq '[.[] | select(.isCrossRepository) | (((.mergedAt|fromdate) - (.createdAt|fromdate))/3600|floor)] | sort | join(",")'`
- Closed fork PRs: duplicates of a fix already on `main` (#131), or superseded by the maintainer's
  own PR (#138 → #139).
- All 45 issues: 38 closed as completed, 1 `wontfix` (#44, a misunderstanding), 6 open. Nearly
  every feature request was built, mostly by the maintainer within days to weeks, and announced
  with the release that has it (#56, #60, #88, #117). The maintainer answers within a day or two
  and asks reporters to confirm and close.
- 19 outside PRs: 13 merged, 3 closed (#131 duplicate, #138 superseded by #139, #169 closed by its
  author a day after opening), 3 open. Review rounds are concrete and get merged once addressed
  (#68, #114, #119).
- Since 2026-11-01 one outside PR merged, ours (#156, opened 2026-11-12, merged 2026-11-18). The
  maintainer works in bursts (2026-11-18, 11-28, 12-06, 12-08, 12-24) and is slow on features:
  #157 and #158 (opt-in config features, 2026-11-13) have no answer after six weeks,
  #164 got its review after three weeks (null handling, a log line, docs wording).

## 8. Our setup and current threads

- Downstream: none. Martin closed our nixpkgs package (NixOS/nixpkgs#580190) on 2026-12-02 after
  moving to Garage's built-in admin; the fleet previously ran garage-ui as a container on
  nixos-nvme (`nix-presets` `containers/garage-ui.nix`).
- Clone at `~/Develop/github.com/Noooste/garage-ui` (jj, `origin` upstream); fork
  `kleinbem/garage-ui` (remote `fork`). Fork PRs' CI waits for the maintainer's approval
  (`action_required`) until the first one merges (#156 merged 2026-11-18; whether later
  PRs skip the approval is not yet observed).
- Noooste/garage-ui#156 merged 2026-11-18 (fb0e397): `CONTRIBUTING.md` now points security
  reports to private vulnerability reporting.
- Upstream now ships its own flake (section 3); its `nix/package.nix` uses the same
  `--set-default GARAGE_UI_SERVER_FRONTEND_PATH` wrapper as our nixpkgs package.
- PRs for Noooste/garage-ui#145 (runtime frontend fallback) and Noooste/garage-ui#146
  (`-version`) were prepared locally in workspaces `garage-ui.ws/frontend-fallback` and
  `garage-ui.ws/version-flag`; Martin closed both of his issues on 2026-12-02 with the nixpkgs PR,
  so nothing is waiting there.
- Packaging notes (2026-11-01):
  - The wrapper sets `GARAGE_UI_SERVER_FRONTEND_PATH`, because the frontend default is the
    CWD-relative `./frontend/dist` (`internal/routes/routes.go`), and that env var outranks a
    config file's `server.frontend_path` (upstream request #145 was closed without landing).
  - No `versionCheckHook`, because the binary has no `--version` flag (upstream request #146
    was closed without landing; 3f94184 added only `--healthcheck`).
- Workarounds in the fleet container (nix-presets `containers/garage-ui.nix`, 2026-11-01):
  - Token login stays off because it is always full admin: Noooste/garage-ui#148.
  - The read-only admin token needs `GetKeyInfo`, which also reads every key's secret:
    Noooste/garage-ui#149.
  - An assertion refuses to run without a login method. no-link: private security report
    (details stay out of public files until upstream discloses).

## Review checklist

- PR title is Conventional Commits with an allowed type and, if any, an allowed scope (section 4); it becomes the
  squash commit and the changelog line.
- Backend change: `go test -race` passes and `scripts/coverage-gate.sh` floors still hold
  (section 3); new code has tests in the touched package.
- Config change: struct tag, default, `BindEnv`, `config.example.yaml`, README, Helm values and
  README (section 2).
- New API route has `az.Require`; dependency change keeps `nix build .#default` green
  (`vendorHash`, section 3).
- Search showed no fix on `main` and no earlier maintainer decision against it (section 1, #127).
- Edge cases a security-minded reviewer would try (escaping, cookie paths, route collisions) are
  handled or ruled out (#114).
- PR text lists what was run, with versions (section 5).
