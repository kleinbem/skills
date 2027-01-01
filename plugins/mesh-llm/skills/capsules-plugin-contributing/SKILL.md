---
name: capsules-plugin-contributing
description: Use when preparing, updating, or reviewing a pull request to Mesh-LLM/capsules-plugin (the capsules plugin for MeshLLM, with signed exchange records and the Evidence page) to follow its DCO, CI, changelog, commit and PR rules.
disable-model-invocation: true
---

# Mesh-LLM/capsules-plugin contribution workflow

Layer 3 of 3: read `upstream-contributing` and `mesh-llm-org` first (from installed plugin paths, or home-manager links at `~/.agents/skills/<name>/SKILL.md`).
This skill holds only what is specific to Mesh-LLM/capsules-plugin and wins where they differ.

Sources of truth: `AGENTS.md` (since 12-21), `CONTRIBUTING.md`, `SECURITY.md`, `INSTALL.md`,
`CHANGELOG.md`, `docs-site/AGENTS.md` (docs pages), `.github/CODEOWNERS`, `.github/workflows/`
(`ci`, `dco`, `e2e`, `neutrality`, `release`, `settlement-pin`), `docs/REAL-HOST-VERIFICATION.md`.
No PR or issue templates. The repo was `Mesh-LLM/capsules` (and `capsule-emit-mesh` before
0.1.3); old links redirect. As of 2027-01-01: one Rust crate (`crates/evidence-plugin`, binary
`capsules`) plus a pnpm web UI (`web-ui/`) and a docs site (`docs-site/`, #425); latest release
v0.1.33 (12-31), seven in December, four of them after 12-25.

## 0. Hard rules

- **DCO sign-off on every commit**, unlike the rest of the org: the `dco` workflow fails a PR
  with any non-merge commit lacking `Signed-off-by: Name <email>`. The sign-off is Martin's
  certification, so it goes on only after he reviewed the change (`jj describe` adding the
  trailer), never by the agent on its own.
- No agent trailers (org rule). The maintainers' agent marks its issue comments
  "(Ethan's agent)"; commits carry only the sign-off.
- "`main` is protected; every change needs a green CI run and one approving review"
  (`CONTRIBUTING.md`). CODEOWNERS: `@StevenMih @michaelneale @i386 @ndizazzo`.
- No key, token, ledger or data directory in the tree: `scripts/no-keys.sh` fails CI. The
  plugin id stays `capsules`.
- `vectors/` holds pinned external vectors: never edit them here (regenerate at the source,
  update `vectors/SOURCES.md` and `SHA256SUMS`).
- `skills/capsules-evidence/SKILL.md` changes in the same PR as any command, flag, exit code or
  output it describes, and each touched command is run as written (`AGENTS.md`).

## 1. Before starting

- Work is coordinated through issues: Ethan Zhang's agent posts "Started: …" / "Released: …"
  claims and a "How ack" plan; Steven Mih writes requirements and gates tags. Read the issue's
  last comments for a live claim before working on it, and name the issue in the PR.
- **On hold since 2026-12-31:** Steven ruled "lets hold mesh till done with go work is done then
  we port rust and other after" (relayed by Ethan's agent in #771). The agent closed #867
  unmerged for it and stopped the `evidence-interop/3` move. Read #771 for whether the hold
  still stands before proposing work.
- Related trackers worth knowing (01-01): #52 (depend on mesh-llm-plugin by published
  version, not git rev; crates.io still ends at 0.78.1, waits on Mesh-LLM/mesh-llm#3150) and
  #291 (the org's plugin CI standard, deliberately not applied here) are open; #281 (host
  version and plugin catalog) was closed on 12-27.
- Outside PRs are rare: #290 (Windows `.zip`, issue #288 first) merged by Steven in 14 h;
  #285 (Steven) closed in favour of Ethan's #286; ours, #310, took 15 days (section 7).

## 2. Designing the change

- Every change gets its own `changelog.d/<name>.md` (`AGENTS.md`, in use since 12-18), no longer
  a line in `CHANGELOG.md`, which #310 had to be rebased for more than once: a `### Added`/
  `### Changed`/`### Fixed` heading, then one bullet with a bold first sentence saying what
  changed, issue and spec references in parentheses, then why. The release prep PR
  (`chore(release): prepare 0.1.N`, e.g. #773) moves them into `CHANGELOG.md`.
- `Cargo.toml` explains each dependency in a comment (why it's here, why that version);
  keep that when you touch one. Dev-dependencies `rmcp` and `prost` must match what
  mesh-llm-plugin pins.
- mesh-llm-plugin is `"0.81"` with a `[patch.crates-io]` git rev (`8b7f1186`, the merge of
  Mesh-LLM/mesh-llm#3380), because no published crate has `announce_plugin_key` or
  `request_receipt_evidence` (#52); #310 (ours) had moved it to v0.80.0's commit.
  Moving that rev pulls protocol changes: the stand-in hosts in `tests/*_interop.rs` build
  `InitializeRequest`/`RpcRequest`/`InvokeServiceRequest` literally and break on new fields.
- `plugin.toml` declares `min_host_version` (checked by `scripts/check-plugin-toml.sh`); the
  comment above it says which mesh-llm-plugin it builds on.
- `cargo update -p <crate>` can re-unify other crates (in November an update dropped a locked
  `evidence-request` 0.6.0 for 0.7.0; the lock deliberately holds older lines of the ASG crates
  beside the current ones). Keep the lock diff to the packages you meant and verify with
  `cargo metadata --locked`.
- Mutants (`gates/mutants.json`, `vectors/parity/referee/mutants.json`): a behaviour change in
  a checked path must keep each mutant failing its named tests. Since #401 they run once, on
  Linux, in six parallel shards; every row is in exactly one shard (`scripts/mutant-shards.test.sh`).
- The ASG libraries (agent-action-capsule, capsule-*, checkpointed-local-log, evidencebook) are
  pinned by exact version; Dependabot opens one grouped `chore(deps)` PR for them weekly (#439).

## 3. Building and validating on NixOS

- Toolchain pinned in `rust-toolchain.toml` and `ci.yml`/`release.yml` (`RUST_TOOLCHAIN`,
  1.97.1 on 01-01; `scripts/check.sh repo` fails when they differ, #401); use it (`rustup` via
  `nix shell nixpkgs#rustup`), not nixpkgs' rustc: a newer compiler adds lints CI doesn't have.
- Before every push: `scripts/check-touched.sh` (`CONTRIBUTING.md`, #530): the key scan, then
  lint, format, type check and tests of what changed since `origin/main` (`ASG_CHECK_BASE`
  overrides, `--plan` prints the list). `--full` is the whole `scripts/check.sh`, every PR job's
  steps including the two-node e2e (downloads a pinned mesh-llm release and a model, about 1 GB;
  `CHECK_E2E=0` skips it and says so). One step:
  `scripts/check.sh rust|mutants [K/N]|web-ui|repo|package|e2e`. The full run
  needs Node 24, pnpm, python3, jq, GNU tar and touch, zip/unzip. For the exact CI, `ci.yml` has
  `workflow_dispatch`, so the fork runs it:
  enable Actions on `kleinbem/capsules-plugin`, keep `release` and `neutrality` disabled
  there, push the branch, `gh workflow run ci.yml -R kleinbem/capsules-plugin --ref <branch>`.
  `e2e.yml` (two real nodes on a pinned mesh-llm release) dispatches the same way.
- `kleinbem/mesh-llm-ci` `run.yml` skips the repository's own setup actions where it has none
  since kleinbem/mesh-llm-ci#24 (11-26), so its macOS and Windows rows should work here too
  (shown for buzz-app; not yet tried on this repo).
- `scripts/check.sh rust` runs fmt, clippy, the unit tests on all threads and the interop tests
  in `tests/` one at a time (they share ports). CI gives that step an empty `TMPDIR` and fails
  on anything left in it (`ci.yml`, #805): a test removes what it makes.
- Compare a failure with an unmodified `main` run on the fork before blaming the change: on
  11-18 the e2e failed on main too (History page vs `history_card/2`, #303, fix in #304).
- Another host version for the e2e: a fork-only commit changing `MESH_LLM_VERSION` and the
  `_ASSET_*`/`_SHA256_*` pairs (the release asset's `digest`), now in `scripts/e2e-inputs.env`
  (#401; pinned to 0.81.0 on 01-01). On 0.78.1 main itself timed out at the third
  node's corroboration, so run main beside the change.

## 4. Commits

- Conventional Commits with a scope: `feat(evidence-plugin): …`, `fix(web-ui): …`,
  `chore(release): …`, `test(e2e): …`, `chore(evidence-plugin): …` for dependency moves.
- Squash merges: the PR title becomes the commit, with `(#N)`; the squashed body lists each
  commit with its `Signed-off-by`.

## 5. Pull request

- No template. #290 used `Closes #N`, `## Original problem` and `## Fix`; Ethan's December bodies
  have no headings (none in the last 25, 01-01). Martin's text stays in his voice: result first, why it's needed, test runs.
- Check runs on a PR: `ci` (plugin on linux-x86_64, linux-arm64, macos-arm64, a Windows
  subset on x86_64 and ARM64 since #470; web UI on three; six mutant shards; checks; evidence
  interop profile; settlement report; reproducible package), `dco`, `neutrality`, CodeRabbit
  (skipped on recent PRs). The e2e runs nightly, with the `run-e2e` label, and on PRs whose paths
  `scripts/e2e-scope.sh` selects (#307, #401), in two jobs: the pinned mesh-llm release (about
  25 min) and mesh-llm `main` built from source with an Ollama and a vLLM leg (about an hour on
  #795). A failure in the second can come from mesh-llm; its summary names the commit.

## 6. CI and bots

- `neutrality` runs on `workflow_run` of `dco` with a secret word list and reports as a commit
  status on the PR head. A failure says only that it failed, never the term, on any event; a
  maintainer who holds the list runs the scanner locally (`CONTRIBUTING.md`). A head without the
  status hasn't been checked: push again or ask for a re-run.
- Releases: a maintainer pushes `vX.Y.Z`; `release.yml` builds five targets reproducibly (Windows
  ARM64 since #470), writes `SHA256SUMS` and attestations. Nothing reaches users until the catalog
  (`meshllm/plugin-catalog` on Hugging Face) pins the release (#281).

## 7. What the history shows

```bash
gh pr list -R Mesh-LLM/capsules-plugin --state merged --limit 40 --json author,mergedBy,createdAt,mergedAt \
  --jq '.[] | "\(.author.login)/\(.mergedBy.login): \((((.mergedAt|fromdate)-(.createdAt|fromdate))/3600|floor))h"'
# since a date: --search 'merged:>=2026-12-01' --limit 400
```

- 2026-11-18: 39 of the last 40 merged PRs are Ethan's (his fork, mostly self-merged within
  2 h); #290 (Virgile-pct) merged by Steven after 14 h. No review comments in the API: the
  discussion happens in issues.
- 2026-12-01: all 73 squash merges since 11-18 are Ethan's
  (`git log --since=2026-11-18 --format=%an origin/main | sort | uniq -c`).
- 2027-01-01, since 12-01: 200 PRs merged, median under an hour from opening; 195 are Ethan's,
  two i386's, two Dependabot's, one ours. All 39 since 12-25 are Ethan's, merged by himself.
- Ours, #310 (opened 11-19, merged 12-04 by Steven): Ethan's agent reviewed and approved it on
  the PR, asked for the changelog bullet to move, and it needed several rebases because `main`
  kept touching `CHANGELOG.md`. Quote the fork CI and e2e runs in the PR: the agent checks them.

## 8. Our setup and current threads

- Clone `~/Develop/github.com/Mesh-LLM/capsules-plugin`, remotes `origin` (upstream) and `fork`
  (`kleinbem/capsules-plugin`).
- nixpkgs: `mesh-llmPlugins.capsules` (NixOS/nixpkgs#583565, still open). Its `postPatch` lets
  mesh-llm-plugin's `build.rs` honour `PROTOC`; v0.1.28 is the first release whose pin has
  Mesh-LLM/mesh-llm#2448 (through #310), so drop the patch when moving to it or later.

## Review checklist

- Every commit will carry Martin's `Signed-off-by` before the PR opens (section 0).
- A `changelog.d/` entry in the repo's style, no edit to `CHANGELOG.md` (section 2).
- Lock diff limited to the intended packages; `cargo metadata --locked` passes (section 2).
- `scripts/check-touched.sh` passed before the push, and fork CI is green on all plugin rows and the
  web UI; failures compared with `main` (section 3).
- A mesh-llm-plugin move: the e2e's real-host run passes and `min_host_version` is still right.
- The PR names its issue and doesn't collide with a live "Started:" claim (section 1).
