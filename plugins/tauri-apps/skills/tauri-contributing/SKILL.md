---
name: tauri-contributing
description: Use when preparing an issue or PR for tauri-apps/tauri (core, CLI, bundler), or when building or testing it on NixOS; covers the AI tool policy and ai-slop closures, the dev base branch, covector change files, signed commits, issue forms, CI, bundler reviewers, outside-PR history, and the GStreamer asset plugin download that affects nixpkgs packaging.
disable-model-invocation: true
---

# tauri-apps/tauri Contribution Workflow

Layer 3 of 3: read `upstream-contributing` and `tauri-apps-org` first (as files,
`~/.agents/skills/<name>/SKILL.md`). This skill holds only what is specific to tauri and wins
where they differ.

Sources of truth: `.github/CONTRIBUTING.md` (no `AGENTS.md`, `CLAUDE.md` or repo-local skills),
`.github/PULL_REQUEST_TEMPLATE.md`, `.github/ISSUE_TEMPLATE/` (`bug_report.yml`,
`feature_request.yml`, `docs_report.yml`), `.changes/README.md` and `.changes/config.json`,
`.github/workflows/`, `ARCHITECTURE.md`, `SECURITY.md`, `crates/tauri-cli/ENVIRONMENT_VARIABLES.md`.
Summary as of 2027-01-01.

Apache-2.0/MIT, about 114k stars. Default and PR base branch **`dev`** (the `1.x` and `2.11`
branches are for backports; `v3` holds the 3.0 alphas, and `dev` is merged into it). Releases are cut
by covector; tauri 2.13.1, tauri-cli 2.13.1 and
tauri-bundler 2.11.1 shipped 2026-12-12. Busy repo with fast merges for small, clear PRs.

## 0. Hard rules that decide the agent's role

- **AI tool policy** (org skill, quoted there): everything submitted is reviewed and tested by
  Martin, and **he answers review comments himself**; the agent supplies facts. Violations are
  closed with `ai-slop` (31 PRs opened 2026-08 to 2026-12 carry it, e.g. tauri-apps/tauri#16443,
  #16512, #16814, #16900, a batch of nine from one author #15851 to #15867). No disclosure required.
- **Features need a greenlit issue first**: "Provide convincing reason to add this feature.
  Ideally you should open a suggestion issue first and have it greenlighted before working on
  it." Bug fixes go straight to a PR with a detailed description or a linked issue.
- **Signed commits** required; no DCO, no CLA.
- Issues: bug form needs "Describe the bug" and the full `tauri info` output (required); feature
  form needs problem and solution. Titles get `[bug] ` / `[feat] ` prefixes from the forms.

## 1. Before starting

- Search issues and PRs with the component noun and the fix's words
  (`gh search issues --include-prs --repo tauri-apps/tauri "<terms>"`); the `scope: bundler`,
  `platform: Linux` and `platform: Nix/NixOS` labels narrow it. Duplicates of open PRs are closed
  ("duplicated with #15710", tauri-apps/tauri#16678; #16441 "duplicate of #16338").
- Check "fixed in `dev`" before filing: the issue guidelines ask for the latest stable or the
  pre-release version used.
- Features that maintainers see as better outside core get closed with that answer
  (tauri-apps/tauri#16511); "super overengineered" fixes too when the maintainer plans a different
  fix (#16672).
- A fix for a bug nobody has reproduced is closed as `ai-slop` until there is a repro
  (tauri-apps/tauri#16900: "Nobody have reproduce this yet nor is this PR's agent"; #16814, where
  the fix then merged from the person who posted the repro, #16844). Reproduce first.

## 2. Designing the change

- Small and readable beats complete: `FabianLars` closed #16443 as `ai-slop` because "it's way to
  verbose … It mixes the fix and a not-so-small refactor in a single commit … the actual change is
  like ~10 lines", then wrote the fix himself (#16630). One fix per PR, no drive-by refactors.
- Read the commit that introduced the code you touch (`git log -S`); its file list is the
  checklist (config field in `crates/tauri-utils/src/config.rs` means regenerating
  `crates/tauri-cli/config.schema.json` and `crates/tauri-schema-generator/schemas/config.schema.json`
  in the same PR, as #15965 did).
- New bundler environment variables are documented in `crates/tauri-cli/ENVIRONMENT_VARIABLES.md`
  (existing: `TAURI_BUNDLER_TOOLS_GITHUB_MIRROR`, `TAURI_BUNDLER_TOOLS_GITHUB_MIRROR_TEMPLATE`).
- New files need the license header (`check license headers` workflow):
  `// Copyright 2019-2024 Tauri Programme within The Commons Conservancy` plus the two SPDX lines
  (`Apache-2.0`, `MIT`).
- Code comments: reviewers delete comments that restate the code ("this is clear, no need to
  extra comments", #16453) and ask to explain *why* instead (#16438), with a link to the issue the
  code works around (#16778, #16844).
- Tests only where they prove something: reviewers have small ones removed ("useless test, remove",
  #16842; "these tests are really not that useful", #16883; also #16775, #16844, #16878) and heavy
  ones removed or `#[ignore]`d (#16778).

## 3. Building and validating on NixOS

- MSRV 1.92 (`Cargo.toml`), edition 2024; CI tests the bundler on 1.92 and lints on stable.
- Bundler only: `cargo test --manifest-path crates/tauri-bundler/Cargo.toml` (what
  `test-bundler.yml` runs on Linux, macOS, Windows). The CLI: `cargo install --path crates/tauri-cli --debug`
  then `cargo tauri build` in an example (`examples/helloworld`, `examples/api`, `examples/streaming`).
- Linux system libraries (WebKitGTK 4.1, libsoup 3, GTK 3, GStreamer for media) come from a Nix
  env; take the inputs from nixpkgs' `cargo-tauri` package and the app packages built with it.
- Match CI: `cargo fmt --all -- --check`, `cargo clippy --all-targets --all-features -- -D warnings`,
  `taplo fmt --check`, and `pnpm format:check` (prettier) when JS or Markdown changed.

## 4. Commits

- Squash merge: the PR title is the commit. Commits on the branch may be many and small.
- Signed (jj signs with the YubiKey key).
- Merged commits carry `Co-authored-by: Claude …` trailers from other contributors (#16564,
  #15929); allowed, not required.

## 5. Pull request

- Title: Conventional Commits with scope, from the template: `fix(windows): …`, `feat: add
  \`Window::set_fullscreen\``; bad: `fix #7123`, `update docs`. For a bug with an issue,
  `CONTRIBUTING.md` asks for `(fix #N)` in the title: `fix(bundler): only check NSIS.exe on Windows (fix #16485)`.
- Body: the template is an HTML comment only; reference the issue (`Closes #N`), then what was
  wrong, why, and how it was tested. Good model: #16564 (cause in two sentences, then a table of
  Xcode versions with and without the fix).
- **Change file** for anything that should be released: `.changes/<descriptive-name>.md`:
  ```md
  ---
  "tauri-bundler": patch:bug
  "tauri-cli": patch:bug
  ---

  One or two sentences for the release notes.
  ```
  Every package needs a tag from `.changes/config.json` (`feat`, `enhance`, `bug`, `perf`,
  `changes`, `sec`, `deps`, `breaking`), checked by `check change tags`. Name only the changed
  package; dependents bump automatically. A CLI change lists both `tauri-cli` and
  `@tauri-apps/cli`. Reviewers fix wrong bumps, tags or missing packages by suggestion (#16688,
  #16453, #16439, #16839, #16844, #16851).
- Open as draft while in progress (template item 6).

## 6. CI and bots

- On every PR: `covector` status (comments the release plan), `check license headers`,
  rustfmt, prettier, taplo, clippy on five targets, core tests on Linux, macOS, Windows,
  Socket Security. Path-filtered: `test tauri-bundler` (bundler, utils, macos-sign, Cargo files),
  `test tauri-cli`, `check generated files`, `check change tags`.
- First-time fork PRs wait for a maintainer to approve the workflows.
- No AI reviewer, no stale bot. Answer review comments in Martin's own words (section 0).

## 7. What the history shows

As of 2027-01-01 (section 3 commands of `contribution-skill-authoring`):
- Merge hours of the last 20 merged fork PRs: 0,1,1,4,4,5,6,8,8,12,12,14,21,22,55,71,87,96,136,141
  (maintainer `Legend-Master` works from a fork too).
  Big features wait months: the GStreamer plugin PR (#14402, then #15965) took 2060 hours.
- Mergers of fork PRs (40 merged 2026-12-05 to 12-31): `Legend-Master` 23, `FabianLars` 10,
  `lucasfernog` 4, `amrbashir` 2, `sftse` 1. Bundler reviews (last 40 `bundler` PRs, 2026-12-02):
  `FabianLars` 26, `lucasfernog` 16,
  `Legend-Master` 15, `amrbashir` 10. Linux bundler and AppImage: `FabianLars`; Windows
  NSIS/MSI: `Legend-Master`, `amrbashir`; `lucasfernog` merges larger features.
- Review patterns: wrong change-file bumps or tags fixed by suggestion; requests to generalize a
  platform-specific fix (#16439 "generalize this to run on all platforms"); terse error messages
  (#16451); naming consistent with the rest of the code ("let's keep `payload`", #16679).
- `FabianLars` says he is short on review time ("Drowning in backlog", #14402); don't ping, a
  clear repro and a small diff are what move a PR.

## 8. Our setup and current threads

- No clone or fork yet: clone to `~/Develop/github.com/tauri-apps/tauri` (jj colocated, `origin`
  upstream, `fork` = `kleinbem/tauri`), branch from `dev`.
- Downstream: nixpkgs `cargo-tauri` (2.13.0 on 2027-01-01, our NixOS/nixpkgs#596864) and its
  `cargo-tauri.hook`, which
  builds the `deb` bundle on Linux and copies its `data/usr` into `$out` (buzz-app, berd and other
  Tauri apps).
- **GStreamer asset plugin (#15965):** tauri-bundler 2.11.0 (tauri-cli 2.13.0) downloaded a prebuilt
  `libgsttauriasset-<arch>.so` for every deb, which failed in sandboxed builds. Since 2.11.1
  (tauri-cli 2.13.1, #16711) the CLI embeds the prebuilt files from
  `crates/tauri-bundler/src/bundle/linux/gst-plugin/` (tauri-apps/tauri-gstreamer-plugin release
  `gst-plugin-tauri-v0.0.2`): `gst_plugin.rs` (`extract` / `extract_for_target`) writes them to the
  tools dir (`~/.cache/tauri`, or `<target>/.tauri` with `bundle.useLocalToolsDir`) under
  `gstreamer-1.0/<arch>/`, and `debian.rs` `copy_gst_plugin` still copies one into every deb. No
  network needed anymore, but there is no option or variable to use a locally built plugin, and a
  different file in the tools dir is overwritten.
  - nixpkgs builds the plugin from source (`cargo-tauri.gst-plugin`) and patches the bundler
    (`skip-gst-plugin-download.patch`). The 2.13.1 bump has to rework the patch, not drop it: the
    embedded files are prebuilt binaries.
  - tauri-apps/tauri#16686 (closed by #16711, 2026-12-03): Martin's comment there offered an
    environment variable for a local plugin build; `FabianLars` and `lucasfernog` chose to embed it.
  - tauri-apps/tauri#11468 (open): offline AppImage builds; `FabianLars` suggested pre-filling
    `~/.cache/tauri` as the workaround.
  - tauri-apps/tauri#16523 (open): keep the MSI WebView2 offline installer in the tools dir.
  - tauri-apps/tauri#14402 (closed), #15965 (merged): the plugin's origin; it moved to
    tauri-apps/tauri-gstreamer-plugin (crate `gst-plugin-tauri`, `cargo build --release`, loaded
    via `GST_PLUGIN_PATH`).

## Review checklist

- Base branch is `dev` and the PR is rebased on it (section 0 header, intro).
- A feature links a greenlit suggestion issue (section 0).
- `.changes/*.md` exists for a released change, names only the changed packages, each with a
  valid `bump:tag` (section 5).
- Title is a scoped Conventional Commit, with `(fix #N)` when it fixes an issue (section 5).
- Diff is the minimal fix: no mixed refactor, no comments restating code, no test that proves
  nothing (section 2, #16443, #16842).
- New config fields regenerated both schemas; new env vars documented in
  `ENVIRONMENT_VARIABLES.md`; new files carry the license header (section 2).
- fmt, clippy `-D warnings`, taplo and the bundler tests pass (section 3).
- Commits are signed; review replies are Martin's own words (section 0).
