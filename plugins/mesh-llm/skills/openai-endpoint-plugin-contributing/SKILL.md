---
name: openai-endpoint-plugin-contributing
description: Use when preparing, updating, or reviewing a pull request to Mesh-LLM/openai-endpoint-plugin (the MeshLLM plugin that attaches an external OpenAI-compatible server) to follow its CI, compatibility-doc, commit and PR rules.
disable-model-invocation: true
---

# Mesh-LLM/openai-endpoint-plugin contribution workflow

Layer 3 of 3: read `upstream-contributing` and `mesh-llm-org` first (from installed plugin paths, or home-manager links at `~/.agents/skills/<name>/SKILL.md`).
This skill holds only what is specific to Mesh-LLM/openai-endpoint-plugin and wins where they differ.

Sources of truth: `README.md` (Compatibility, Development checks, Release Archives),
`.github/workflows/ci.yml` and `release.yml`, `docs-site/AGENTS.md` for docs pages (#7). No
`CONTRIBUTING.md`, root `AGENTS.md`, templates, CODEOWNERS or DCO. The repo was
`Mesh-LLM/openai-endpoint` (#4). As of 2027-01-01: one small crate (`src/lib.rs`,
`src/endpoint_settings.rs`, `src/main.rs`, `tests/host_protocol.rs`), PR numbers up to #17,
latest release v0.3.1 (12-12); maintainers i386 and michaelneale.

## 0. Hard rules

- No agent trailers (org rule). No sign-off.
- The plugin id stays `openai-endpoint`: configs and package lookups use it (README).
- Plugin protocol must match the host: 0.1.2 was protocol 2 and fails on Mesh 0.76 (#3); the
  adapter now speaks protocol 3 (README). A mesh-llm-plugin move that changes
  `PROTOCOL_VERSION` is a breaking release.

## 1. Before starting

- Open PRs (01-01) touch the same files: #1 (i386, multiple endpoint URLs, draft; #9 has since
  put multiple servers on main), #2 (MahdiHedhli, bearer auth, `Cargo.toml` and `Cargo.lock`)
  and ours, #6. Expect lock conflicts with both. #17 (michaelneale, 12-29) adds build-provenance
  attestation to `release.yml` (issue #13).
- Plugin repos across the org share the `Mesh-LLM/example-plugin` workflow standard (#5,
  branch `standardize-ci-workflows`); CI changes follow it rather than diverge.

## 2. Designing the change

- mesh-llm-plugin is a git dependency on a mesh-llm **release commit** (`rev` of a `vX.Y.Z`
  tag; README: "using the SDK pinned to that Mesh release commit"). crates.io stops at 0.78.1.
  The maintainers don't hold to it themselves: #8 (i386, 11-29) moved it from v0.76.0's commit
  to `efd30516`, a main commit of 2026-11-01 that no tag points at
  (`git ls-remote --tags https://github.com/Mesh-LLM/mesh-llm`).
- Moving it can need more lock moves than `cargo update -p mesh-llm-plugin` makes: v0.80.0's
  mesh-llm-plugin uses `rmcp::model::ServerConfig` but still says `rmcp = "3"`, and this lock
  had rmcp 3.3.0, which lacks it. Align such crates with mesh-llm's own `Cargo.lock` at that tag.
  #8 now requires `rmcp = "3.4"` directly in `Cargo.toml`.
- Endpoints are configured through plugin settings (#8, `src/endpoint_settings.rs`): the host
  passes them at initialization, and `release.yml` writes `plugin-manifest.json` into each
  archive with `--print-package-manifest`. A settings change touches both and the README's
  configuration guide. Several servers are `[[plugin.settings.upstreams]]` entries with unique
  names (#9); there is no built-in default server: without `url`, `upstreams` or
  `MESH_LLM_PLUGIN_URL` the plugin starts inert (#14).
- Docs follow code: README's Compatibility section names the Mesh host version and protocol
  per adapter release; update it when the release that ships the change is prepared. The
  `docs-site/` pages summarise the README, which stays the source of record: change both, and a
  page answers the six questions in `docs-site/AGENTS.md`.

## 3. Building and validating on NixOS

- CI uses `dtolnay/rust-toolchain@stable`, unpinned: test with current stable
  (`nix shell nixpkgs#rustup`, `cargo +stable`).
- README's checks: `cargo build --release --locked`, `cargo test --locked`,
  `cargo clippy --all-targets --locked -- -D warnings`, plus `cargo fmt --all -- --check`.
- `ci.yml` runs on `pull_request` and pushes to `main` only (no `workflow_dispatch`). For the
  exact CI on all five runners, enable Actions on `kleinbem/openai-endpoint-plugin` (keep
  `Release` disabled there) and open a draft PR inside the fork; close it after.
- The `E2E openai-endpoint` job starts llama.cpp's `llama-server` (pinned tag) with SmolLM2-135M
  and runs `e2e_llama_server_answers_openai_requests`; it is Linux x86_64 only.

## 4. Commits

- Conventional Commits: `fix: …`, `ci: …`, `chore: …`, `build(deps): …`; i386's December titles
  are partly plain sentences.
- Both merge styles are used: #3, #11, #12 and #14 squashed, #5, #7, #8, #9, #15 and #16 merge
  commits. Write every commit message as if it lands on `main`.

## 5. Pull request

- No template. Free text in Martin's voice. #3 is the maintainers' own style: a `## Summary`
  with bullets, then the user workflow and validation.

## 6. CI and bots

- Checks: `Rust (ubuntu-latest | ubuntu-24.04-arm | macos-15 | windows-latest |
  windows-11-arm)` (fmt, clippy, test, build each) and `E2E openai-endpoint`.
- CodeRabbit used to review ready PRs (and skip drafts); on #17 (12-29) it skipped the
  automatic review ("fewer than 10 stars"). The Codex connector was installed on #2 but out
  of quota. Answer every finding (#2's author listed each one with a ✅).
- Releases: a maintainer pushes `vX.Y.Z` (older tags lack the `v`) or dispatches `release.yml`
  from `main`, which then creates the tag (#16); it builds and tests five targets and publishes
  the archives. No changelog file; the version lives in `Cargo.toml` and `plugin.toml`, and the
  release refuses a tag that doesn't match both.

## 7. What the history shows

```bash
gh pr list -R Mesh-LLM/openai-endpoint-plugin --state all --limit 40 \
  --json number,author,state,mergedBy,createdAt,mergedAt \
  --jq '.[] | "#\(.number) \(.author.login) \(.state) by=\(.mergedBy.login // "-")"'
```

- 2026-11-18: #3 and #5 merged by their maintainer authors within 5 h; the two outside or
  draft PRs (#1, #2) have been open since July and August without a review.
- 2027-01-01: every PR merged since 11-29 is i386's (#7 to #9, #11, #12, #14 to #16), none
  since 12-12. #1, #2, our #6 (open since 11-18, now conflicting) and #17 have had no human
  review. Expect a slow answer to outside PRs; the org's Discord is the channel to ask in.

## 8. Our setup and current threads

- Clone `~/Develop/github.com/Mesh-LLM/openai-endpoint-plugin`, remotes `origin` (upstream)
  and `fork` (`kleinbem/openai-endpoint-plugin`).
- nixpkgs: `mesh-llmPlugins.openai-endpoint` (NixOS/nixpkgs#583565, still open). Its `postPatch`
  lets mesh-llm-plugin's `build.rs` honour `PROTOC`; the pin on main since #8 (`efd30516`) has
  Mesh-LLM/mesh-llm#2448, so v0.3.0 and later need no patch, and #6, which moved the pin for
  that, is overtaken.

## Review checklist

- The mesh-llm-plugin `rev` is a release tag's commit, and `PROTOCOL_VERSION` didn't change, or
  the PR says it's breaking (sections 0, 2).
- Lock moves beyond the target crate are only those the new SDK needs (section 2).
- Fork CI green on all five Rust rows and the e2e (section 3).
- README's Compatibility section still true, or the PR says the release prep updates it.
