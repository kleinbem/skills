---
name: documents-plugin-contributing
description: Use when preparing, updating, or reviewing a pull request to Mesh-LLM/documents-plugin to follow its CI, packaging, commit, and PR rules.
disable-model-invocation: true
---

# Mesh-LLM/documents-plugin contribution workflow

Layer 3 of 3: read `upstream-contributing` and `mesh-llm-org` first (from installed plugin paths, or home-manager links at `~/.agents/skills/<name>/SKILL.md`).
This skill holds only what is specific to `Mesh-LLM/documents-plugin` and wins where they differ.

Sources of truth: `README.md`, `plugin.toml`, `scripts/package.sh`, `scripts/smoke.sh`,
`.github/workflows/ci.yml`, and `release.yml`. No `CONTRIBUTING.md`, `AGENTS.md`, PR template,
`CODEOWNERS`, or DCO. As of 2026-12-25: one Rust crate (`src/`, `tests/`), PR numbers up to #5;
maintainers `michaelneale` and `i386`.

## 0. Hard rules

- No agent trailers (org rule). No sign-off.
- The plugin id stays `documents` (`plugin.toml`, `command = "documents"`).
- No disclosure line required.

## 1. Before starting

- Two open PRs as of 2026-12-25: `#3` (i386, Nextra docs site) and `#4` (ours, `--print-package-manifest` plus a `mesh-llm-plugin` bump).
- `scripts/package.sh` invokes `"$pkg/documents$exe" --packaged-manifest > "$pkg/plugin-manifest.json"` — keep `--packaged-manifest` working even when adding `--print-package-manifest` for `mesh-llm` `command = "..."` validation (`Mesh-LLM/mesh-llm#3259`; proposed in `#4`).

## 2. Designing the change

- `mesh-llm-plugin` is a git dependency in `Cargo.toml` (currently pinned at `d6660fa3`, 2026-11-12).
- Uses `SimplePlugin`, `config_schema` / `[plugin.settings]` (`src/settings.rs`), and `request_transform.v1` (`src/transform.rs`).

## 3. Building and validating on NixOS

- CI builds in `--release` because `build.rs` compiles Apache Tika with GraalVM `native-image` once per profile:
  - `cargo fmt --all -- --check`
  - `cargo clippy --release --all-targets --locked -- -D warnings`
  - `cargo test --release --locked`
  - `DOCUMENTS_SKIP_BUILD=1 scripts/package.sh` and `scripts/smoke.sh "$archive"`
- Linux CI installs `patchelf` and `zlib1g-dev`. Runs on `ubuntu-22.04`, `ubuntu-22.04-arm`, `macos-15`, `macos-15-intel`, and `windows-latest`.
- Windows ARM64 has its own reusable workflow, `windows-arm64.yml` on `windows-11-arm` (`#5`): `extractous` is excluded on that target, so it tests with `--lib --bins` only and packages the native plugin with the x64 Tika worker from the Windows x64 job.

## 4. Commits and pull requests

- Conventional Commits (`fix: …`, `ci: …`).
- No PR template; free text in Martin's voice with a concise summary and validation results.

## 5. What the history shows

```bash
gh pr list -R Mesh-LLM/documents-plugin --state all --limit 20 --json number,author,state,isCrossRepository,createdAt,mergedAt
```

- As of 2026-12-25: 2 merged PRs (`#2` `michaelneale`, `#5` `i386`), 1 closed (`#1`), 2 open (`#3`, `#4`); no external fork PRs merged yet. Our `#4`, open since 12-04, has had only CodeRabbit's check and no human review.

## 6. Our setup

- Clone `~/Develop/github.com/Mesh-LLM/documents-plugin`, fork `kleinbem/documents-plugin`.
