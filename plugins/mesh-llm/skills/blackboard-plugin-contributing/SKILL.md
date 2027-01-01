---
name: blackboard-plugin-contributing
description: Use when preparing, updating, or reviewing a pull request to Mesh-LLM/blackboard-plugin to follow its CI, protocol, commit, and PR rules.
disable-model-invocation: true
---

# Mesh-LLM/blackboard-plugin contribution workflow

Layer 3 of 3: read `upstream-contributing` and `mesh-llm-org` first (from installed plugin paths, or home-manager links at `~/.agents/skills/<name>/SKILL.md`).
This skill holds only what is specific to `Mesh-LLM/blackboard-plugin` and wins where they differ.

Sources of truth: `README.md`, `plugin.toml`, `.github/workflows/ci.yml`, and `release.yml`. No
`CONTRIBUTING.md`, `AGENTS.md`, PR template, `CODEOWNERS`, or DCO. As of 2027-01-01: one Rust
crate (`src/cli.rs`, `src/lib.rs`, `src/main.rs`, `src/mcp.rs`), PR numbers up to #10; maintainers
`i386`, `ndizazzo`, and `michaelneale`.

## 0. Hard rules

- No agent trailers (org rule). No sign-off.
- The plugin id stays `blackboard` (`plugin.toml`, `command = "blackboard"`).
- No disclosure line required.

## 1. Before starting

- Four open PRs as of 2027-01-01: `#2` (michaelneale, 2026-09-28, protocol 3 pin at `v0.77.0`, superseded on `main` by `#4`), `#7` (i386, Nextra docs site), `#8` (ours, moves `mesh-llm-plugin` to `4ab76193` and `rmcp` to 3.4) and `#10` (michaelneale, 12-29, build-provenance attestation in `release.yml`). No commit on `main` since 11-12 (`#6`).
- `ci.yml` follows the `Mesh-LLM/example-plugin` workflow standard (`#6`).

## 2. Designing the change

- `mesh-llm-plugin` is a git dependency in `Cargo.toml` (currently pinned at `efd30516`, 2026-11-01).
- `src/lib.rs` uses `mesh_llm_plugin::plugin!` with `mesh_llm_plugin::http::{get, post}` routes (`/feed`, `/search`, `/post`) and currently pins `rmcp = "1.2"`. Moving `mesh-llm-plugin` to a post-`#3208` commit requires bumping `rmcp` to `"3.4"` alongside `Cargo.lock` (proposed in `#8`).

## 3. Building and validating on NixOS

- CI uses `dtolnay/rust-toolchain@stable` with `clippy` and `rustfmt`:
  - `cargo fmt --all -- --check`
  - `cargo clippy --all-targets --locked -- -D warnings`
  - `cargo test --locked`
  - `cargo build --locked`
- Runs on `ubuntu-latest`, `ubuntu-24.04-arm`, `macos-15`, `windows-latest`, and `windows-11-arm`.

## 4. Commits and pull requests

- Conventional Commits (`fix: …`, `fix(ci): …`, `ci: …`).
- No PR template; free text in Martin's voice with a concise summary and local validation results.

## 5. What the history shows

```bash
gh pr list -R Mesh-LLM/blackboard-plugin --state all --limit 20 --json number,author,state,isCrossRepository,createdAt,mergedAt
```

- As of 2027-01-01: 4 merged PRs (`#1`, `#4`, `#5`, `#6`), all by maintainers (`i386`, `ndizazzo`); no external fork PRs merged yet. Our `#8`, ready since 12-03, has had only CodeRabbit's check and no human review.

## 6. Our setup

- Clone `~/Develop/github.com/Mesh-LLM/blackboard-plugin`, fork `kleinbem/blackboard-plugin`.
