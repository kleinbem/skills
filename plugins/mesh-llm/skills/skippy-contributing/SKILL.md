---
name: skippy-contributing
description: Use when preparing, updating, or reviewing a pull request or issue for Mesh-LLM/skippy (Skippy inference runtime, CLI, llama.cpp patches, skippy-api) to follow its build, validation, acceptance-criteria gate, and PR rules.
disable-model-invocation: true
---

# Mesh-LLM/skippy Contribution & PR Workflow

Layer 3 of 3: read `upstream-contributing` and `mesh-llm-org` first (from installed plugin paths, or home-manager links at `~/.agents/skills/<name>/SKILL.md`).
This skill holds only what is specific to `Mesh-LLM/skippy` and wins where they differ.
PR and issue numbers (`#108`) refer to `Mesh-LLM/skippy` unless another repository is named.

Sources of truth in the repo: `CONTRIBUTING.md`, `AGENTS.md`, `.github/PULL_REQUEST_TEMPLATE.md`,
`.github/workflows/pr-checks.yml`, `.github/workflows/ci-pr.yml`, `.github/scripts/pr-checks.cjs`,
`SECURITY.md` (#468), `clippy.toml`, `rust-toolchain.toml`, `Justfile`, and `.agents/skills/`
(`strong-types`, `manage-ci`, `skippy-scheduler`, `trace-history`, `gpu-counters`, `release-notes`,
`hillclimb`).
Summary as of 2027-01-01. The repository was transferred from `general-inference/skippy` to
`Mesh-LLM/skippy` and made public in #108; active maintainers are `i386` (James Dumay), `jaredwy`,
and `michaelneale`.

## 0. Hard rules that decide the agent's role

- **AI attribution:** no rule in this repo, and relay-agent co-author trailers land on main
  (e.g. `Melkor <…@buzz.gdk.so>` on 12 commits since 11-22; `sunny`, `NeonFlux` and
  `Claude Opus … <noreply@anthropic.com>` in the last week of December, c6a69e65, f7788585). Our
  default (`mesh-llm-org`): no
  agent trailers in commits or the squashed PR message; do not add AI disclosure to PR text by
  default (leave any attribution decision to Martin).
  Agent drafts, Martin reviews.
- **No DCO sign-off**, but the PR template's **Acceptance criteria** checkbox includes an explicit
  Apache-2.0 contribution license agreement (`- [x] I agree to license my contributions under the Apache License, Version 2.0.`). Martin generally agrees to this license grant (2026-11-22), so it may be ticked on draft PRs prepared for him.
- **No issue required:** `AGENTS.md` and the PR template explicitly state "An issue is not required."
  Search open/closed issues and PRs first as usual (`upstream-contributing`, section 1).
- **External fork PRs:** Martin does not have write access to `Mesh-LLM/skippy` (unlike
  `Mesh-LLM/mesh-llm`). External fork PRs require workflow approval from a `Mesh-LLM` member with
  write access; since #213 (2026-11-26) the approved candidate then runs the selected CI and
  inference on native hardware through `fork-native.yml` (section 6).

## 1. Before starting

1. Read `AGENTS.md` and `CONTRIBUTING.md`, plus `.agents/skills/strong-types/SKILL.md` before adding
   domain types in `crates/` (or `skippy_api/AGENTS.md` and `skippy_api/TYPE-RULES.md` for C++),
   `skippy-scheduler` before changing step scheduling or cache eviction, `trace-history` before a
   performance fix. `just hooks-install` once per clone checks commit subjects locally.
2. Search `Mesh-LLM/skippy` AND `Mesh-LLM/mesh-llm` for existing issues/PRs: Skippy was split out of
   `Mesh-LLM/mesh-llm` (consumed externally in `Mesh-LLM/mesh-llm#3193`), so older discussions or
   open PRs may still live in `Mesh-LLM/mesh-llm`.
3. Note active consolidations before touching CLI crates (e.g. #111 plans to fold `skippy-quantize`
   into `skippy-cli`).
4. A MeshLLM change that needs a Skippy change: Mesh-LLM/mesh-llm builds against a Skippy checkout
   or ref with `scripts/skippy-source.sh`, and its CI tests one with a `Skippy-Ref: pull/<N>` line
   in the Mesh PR body (test-only; mesh-llm#3224). The Mesh PR merges after the change is on this
   repo's `main` and mesh-llm's `Cargo.lock` moves to it: mesh-llm follows `main` by git since
   mesh-llm#3410 (2026-12-16), no release needed.

## 2. Designing the change

- **Layout:** root Cargo workspace owns `crates/*`, `tools/process-supervision` and, since #463,
  the Rust facade crates in `skippy-api-rs/` (`AGENTS.md` still calls it a separate workspace);
  `skippy_api/` is the C++ facade.
  Native `llama.cpp` source is pinned in `llama_cpp/upstream.txt` with ordered patch queues under
  `llama_cpp/patches/`.
- **Clippy limits (`clippy.toml`):** `cognitive-complexity-threshold = 20`,
  `too-many-lines-threshold = 200`, both warned in `[workspace.lints.clippy]` and denied in CI;
  since #561 also a `disallowed-methods` list. Extract separable responsibilities rather than
  silencing warnings.
- **Offline default tests (`CONTRIBUTING.md`, `AGENTS.md`):** default tests must run offline with
  isolated temporary state—no network, no writable `HOME`, no undeclared system tools, and no
  missing-fixture/device skips pretending to pass hardware qualification.
- **Native ABI & patches (`AGENTS.md`):** keep `llama_cpp/upstream.txt`, patch queues, ABI
  declarations, Rust bindings/version constants, and generated docs in lockstep. Model-specific
  behavior belongs in model builders, not family-name branches in shared stage machinery.
  A patch added or changed moves the queue digest: rebase on `main`'s queue first (patch numbers
  collide between open PRs), then regenerate `crates/skippy-api/src/native-recipe.json`
  (`scripts/lib/native_recipe.py`). i386 recomputes it on every such PR (#233, #340, #341, #404,
  #471).
- **Source comments (`AGENTS.md`, #380):** say what the code is and why, understandable in a fresh
  checkout; no reviewer handles, review rounds, planning labels or "used to" stories (those go in
  the PR body), and an issue link only when a reader needs its content.
- **What i386's reviews keep asking for** (December): a fusion or kernel matcher proves everything
  its kernel ignores: weight scales, reshaped rows, a second consumer of a view (#316, #469, #587,
  #608); arithmetic holds at the extremes: `i32::MAX`, `f32::MAX`, huge logits (#312, #317, #475,
  #490); a scheduler or cache change links its benchmark against a matched baseline (#383, #470,
  #523). His findings now come ranked (`P1`, `P2`), each with the case he ran (#699, #700).
- **Build scripts (`AGENTS.md`):** prefer shell for simple orchestration and Python for structured
  manifest parsing / verification under `scripts/`. Honor supplied native source inputs without
  downloading replacements.
- **Performance claims (`AGENTS.md`, #231):** use the pinned InferenceKit wrapper
  `scripts/inferencekit.sh` and `docs-site/content/contributing/index.mdx`; record workload,
  hardware, model, baseline, quality evidence and result. It doesn't replace model and hardware
  qualification.

## 3. Building and validating on NixOS

- **Toolchain (`rust-toolchain.toml`):** Rust `1.100.1` (#493; `clippy`, `rustfmt`). Use `Just` (`just build`,
  `just test`, `just lint`) or run Cargo serially in each checkout (`AGENTS.md`: never run concurrent
  Cargo commands in one checkout).
- **Changed Rust crates (`AGENTS.md`):** run `cargo fmt --check`, focused `cargo check`,
  warning-denying all-target Clippy (`cargo clippy --all-targets -- -D warnings`), and full tests
  including integration and doc tests (`cargo test`).
- **Windows ARM64 (`CONTRIBUTING.md`, #248):** `just build cpu` follows the machine's
  architecture; from x64, `scripts/build-windows.ps1 -Backend cpu -TargetArch arm64` (Rust
  `aarch64-pc-windows-msvc` target, VS ARM64 MSVC and LLVM Clang components).
- **Standalone CLI / dynamic runtime:** `just skippy-cli-build` builds `skippy-cli` with
  `--features dynamic-native-runtime`; runtime discovery reads `SKIPPY_NATIVE_RUNTIME_BUNDLE_DIR`
  (not `MESH_LLM_NATIVE_RUNTIME_BUNDLE_DIR`).
- **Packaging sanity check:** `kleinbem/nix-packages` has `canary/skippy/run.sh` (nightly workflow
  `Canary: skippy`) building `skippy-native-runtime`, `skippy`, `skippy-tools`, and `serve` against
  `Mesh-LLM/skippy` `main`.

## 4. Commits

- **Titles: Conventional Commits, enforced** since #410 (2026-12-11): the repository squash-merges,
  so the PR title becomes the commit subject on main, and the `Commit convention` job in
  `pr-checks.yml` checks it with `scripts/check-conventional-commit.py` (type decides the
  release-notes section; subject at most 100 characters). Check a title locally with
  `python3 scripts/check-conventional-commit.py --message "<title>"`. A `Release-Notes: <Section>`
  trailer in the PR body overrides the section, `BREAKING CHANGE: <what>` marks a breaking change.
  Scopes are free-form and
  lowercase: `fix(serving)`, `fix(ci)`, `fix(runtime)` are common; `fix(build)` for build and
  packaging scripts (#467), `fix(release)` for the release workflow. Before #410 titles were
  plain imperative sentences.
- **No agent trailers** (`mesh-llm-org`); no DCO `Signed-off-by:`.

## 5. Pull request

- **Mandatory template:** always use `.github/PULL_REQUEST_TEMPLATE.md` verbatim as the base
  (`Original problem`, `Diagnostics`, `Fix`, optional `Usage`/`Architecture`/`Compatibility`,
  `Validation`, and `Acceptance criteria`).
- **Enforced gate (`PR checks` / `.github/scripts/pr-checks.cjs`, added in #159):** rejects missing
  or unchecked items in `## Acceptance criteria`. Retain both standard checkboxes:
  - `- [ ] I ran the relevant local checks, or explained why they do not apply.`
  - `- [ ] I agree to license my contributions under the Apache License, Version 2.0.`
  Check them only when satisfied; editing the PR description re-triggers `PR checks`.
- Keep `Validation` separate from `Original problem` and `Fix`; state exact commands, features,
  observed results, and any unrun checks with reasons.
- **GitHub Actions changes** need a `## Workflow diagrams` section: labeled **Before** and
  **After** Mermaid diagrams per affected workflow (and shared composite action), showing
  triggers, job dependencies, artifact handoffs and gates (template and `AGENTS.md`, since
  2026-11-22, merged with #72).

## 6. CI and bots

- **Required gate:** `PR checks` (`.github/workflows/pr-checks.yml`, `Evaluate aggregate PR checks`)
  validates the PR body's acceptance criteria and aggregates every applicable workflow (`CI PR`,
  `Documentation PR`, `CI images PR`, etc.) plus external check runs and commit statuses.
- **Fork routing (#108, #213):** a fork PR's own `pull_request` run waits for a `Mesh-LLM`
  member's workflow approval and selects no checks: it is only the approval gate. On its success
  `fork-native.yml` ("Approved fork CI", `workflow_run`) admits the candidate SHA and runs the
  selected CI and inference with protected code, at the same native trust boundary as a trusted
  branch but without publication credentials. So a fork's lint or test failure shows up only
  after approval, and `PR checks` shows an unapproved run as pending, not failed (49c81e7).
  Maintainers review the whole candidate, workflow changes included, before approving
  (`manage-ci`).
- **New CI since December:** `deny.yml` (#397), cargo-machete (#354), and an inference performance
  comparison on request (`inference-performance-pr.yml`, `/perf`, #474). A job that calls a recipe
  the branch doesn't have yet fails until the branch takes `main` in (#461). `windows-tests.yml`
  (#684, 2026-12-31) runs Clippy and the Rust tests that need no native engine on hosted Windows
  for PRs touching `crates/`; it is outside `PR checks` and never gates a merge (`manage-ci`).
  `inference-retry.yml` now also re-runs an approved fork PR's run when only the lab failed
  (#637); `PR checks` stays pending meanwhile.
- **CodeRabbit** comments on most PRs since December (e.g. #461, #498, #602, #615) and CodeQL on
  some (#404, #621); answer both as in mesh-llm. The GI code review agent is gone (#148).
- `main` requires `PR checks` and one approving review (#108).

## 7. What the history shows

Measured 2026-11-22 (`gh pr list -R Mesh-LLM/skippy --state merged --limit 40 --json number,title,author,isCrossRepository`):

- **40 recent merged PRs:** `i386` (31), `jaredwy` (5), `michaelneale` (3), `danielwinterw` (1);
  only 1 cross-repository PR so far (repo went public in #108 with zero external forks at cutover).
- **PR quality bar raised in #157 and #159:** maintainers explicitly tightened PR description
  standards (problem/diagnostics/fix/validation separation) and added the automated acceptance
  criteria gate in `pr-checks.cjs`.
- **CI hygiene:** `i386` actively keeps automation/docs PRs off native builds (#168) and enforces
  strict offline/hermetic default tests (`CONTRIBUTING.md`).
- **2026-12-01, since 11-22:** 88 PRs merged (`git log --since=2026-11-22 --first-parent
  --format=%s origin/main | grep -c '#'`), 20 of them from forks: `Virgile-pct` 12, `kleinbem` 4
  (#170, #171, #194, #203), `iamthesvn` 2, `danielwinterw` 1, `benthecarman` 1 (from the
  "Merge pull request #N from <owner>/…" subjects). Outside PRs are now routine.
- **2026-12-25, since 12-01:** 205 PRs merged (`jaredwy` 78, `i386` 69, `Virgile-pct` 18,
  `michaelneale` 13, `kleinbem` 4), 35 of them from forks: median 68 h from opening to merge,
  a quarter within 10 h, a quarter over a week. `i386` merges most.
- **2027-01-01, since 12-25:** 93 PRs merged, all from 12-28 on (`Virgile-pct` 26, `jaredwy` 16,
  `i386` 12, `ndizazzo` 12, `jeuub` 6, `kleinbem` 3), 43 of them from forks: median 84 h from
  opening to merge, a quarter within 7 h, a quarter over 8 days. `i386` merged 78, `ndizazzo` 9,
  `Virgile-pct` 4.
- **Closed without merging:** mostly PRs replaced by a rebased one, or closed by their author as
  duplicates of an open PR (#673, #674, #677); #469 (Tenstorrent backend)
  because the maintainers don't have the hardware to maintain it.

## 8. Our setup and current threads

- **Fork & clone:** fork `kleinbem/skippy`, clone `/home/martin/Develop/github.com/Mesh-LLM/skippy`
  (`origin` upstream, `fork` ours), jj workspaces under `../skippy.ws/`.
- **Downstream packaging:** `kleinbem/nixpkgs` (`mesh-llm-dev`, `NixOS/nixpkgs#571722` stack) carries
  `skippy-native-runtime`, `skippy`, and `skippy-tools`; `kleinbem/nix-packages` watches `main`
  nightly via `canary/skippy/` (`Canary: skippy`).
- **Carryover PRs from `Mesh-LLM/mesh-llm`:** sibling binary lookup (#170, from
  `Mesh-LLM/mesh-llm#3134`/`#3025`) and CA-less HTTP tests in `skippy-analytics` and
  `skippy-correctness` (#171, from `Mesh-LLM/mesh-llm#3138`/`#2740`), opened as drafts on
  2026-11-22, both merged 2026-11-28; also merged: #194 (offline catalog refresh, 11-28) and
  #203 (prefer CUDA 13, 11-26).
- **December:** merged #293 (12-12), #467 (12-14), #468 (12-15) and #461 (12-16, replaced #460);
  on 12-31 #580 (batches the patch queue), #589 (`Date` headers) and #641 (Linux runtime
  packaging images on Ubuntu 22.04); none open on 2027-01-01. On
  #461 i386 asked for the Vulkan device to be enumerated through the loader instead of inferred
  from the GPU and the ICD manifest separately: check the thing itself, not two hints for it.
  On #641 Virgile-pct noted that merging an image change moves `latest` at once
  (`ci-images.yml`), so the new images went out under `:ubuntu2204` tags and moving the
  packaging jobs in `ci.yml` to them is a follow-up.

## Review checklist

- Does the PR title pass `scripts/check-conventional-commit.py` (Conventional Commits, enforced
  since #410) and match the final diff (`AGENTS.md`)?
- Does the PR body use `.github/PULL_REQUEST_TEMPLATE.md` with `Original problem`, `Diagnostics`,
  `Fix`, `Validation`, and both standard `## Acceptance criteria` checkboxes retained (section 5)?
- For a workflow or composite-action change: Before/After Mermaid diagrams (section 5)?
- Are there zero agent/bot attribution trailers in commits or PR text (`mesh-llm-org`)?
- Do changed crates pass `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` (within
  `clippy.toml`'s complexity 20 / 200-line thresholds), and offline `cargo test` without network,
  CA bundle, or writable `HOME` (`AGENTS.md`, section 2–3)?
- If touching `crates/`, were `.agents/skills/strong-types/SKILL.md` rules checked?
- If touching `llama_cpp/` or ABI, were `upstream.txt`, patch queues, ABI constants, generated
  docs and `native-recipe.json` updated in lockstep on top of current `main` (`AGENTS.md`)?
- Do new comments describe the code, without review or fix history (section 2)?
