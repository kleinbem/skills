---
name: tauri-apps-org
description: >-
  Organization skill for Tauri (tauri-apps/* on GitHub: tauri, wry, tao, plugins-workspace, tauri-gstreamer-plugin, ...): the shared AI tool policy and its ai-slop label, signed commits, covector change files, security reports via private advisories, channels, maintainers, and the repo table. Read after upstream-contributing, before the repository skill.
disable-model-invocation: true
---

# The Tauri organization (tauri-apps)

Layer 2 of 3: read after `upstream-contributing`, before the repository skill; the repository
skill wins where they differ. Sources: tauri-apps/.github (only `profile/README.md` and a
release-drafter config: **no org-wide `CONTRIBUTING`, templates or policies**), so every repo
carries its own `.github/CONTRIBUTING.md`, templates and `SECURITY.md`; compared here for tauri
and plugins-workspace. As of 2027-01-01.

Tauri is run by the Tauri Programme within The Commons Conservancy (copyright line in every file
header). Working groups exist as GitHub teams (`@tauri-apps/wg-tauri`, `wg-devops`; CODEOWNERS is
commented out). Active maintainers who merge outside PRs: `FabianLars`, `Legend-Master`,
`amrbashir`, `lucasfernog`.

## 0. Org-wide hard rules

- **AI Tool Policy** (same section in tauri's and plugins-workspace's `CONTRIBUTING.md`, added in
  tauri-apps/tauri#15002, reworded in #15505):
  > 1. Review and test all LLM-generated content before submitting, you're the one responsible for it, not the AI.
  > 2. Don't use AI to respond to review comments (except for translations).
  >
  > We will close the Pull Request with an `ai-slop` tag if you fail to follow these rules.

  For us: the agent may write code, commits and drafts; Martin reviews and tests everything
  before it goes up, and **Martin answers review comments himself** (the agent gives him facts,
  not reply drafts to paste). No disclosure line or trailer is required; merged commits on
  tauri's `dev` do carry `Co-authored-by: Claude …` trailers (tauri-apps/tauri#16564, #15929,
  #16267), so a trailer is tolerated.
- **Signed commits** ("You have to sign your commits", `CONTRIBUTING.md` and the PR template).
  jj signs with the YubiKey key. No DCO sign-off, no CLA.
- **Change files**: repos versioned by covector (tauri, wry, tao, plugins-workspace,
  tauri-gstreamer-plugin) want a `.changes/<name>.md` for every change that should be released;
  the `covector status` check comments what it will bump. Format and tags are in the repository
  skill.
- **Squash merge**: the PR title becomes the commit; Conventional Commits with a scope
  (`fix(bundler): …`, `feat(cli): …`).
- **Issues are for bugs and feature requests only**; questions go to Discord and non-conforming
  issues are "closed immediately". A bug without repro steps is labelled `status: needs repro`
  and closed after 5 days without an answer.

## 1. Org-wide facts

- **Security:** GitHub private vulnerability reporting in the affected repo ("DON'T create a
  pull-request, DON'T file an issue … DON'T mention it on Discord"); plugin reports go to
  plugins-workspace. Martin files; never details in public.
- **Channels:** Discord (discord.com/invite/tauri) for questions and for "let us know that you
  want to contribute"; GitHub Discussions are enabled on tauri.
- **Labels with meaning:** `ai-slop` (closed under the AI policy), `duplicate`,
  `hacktoberfest-spam`, `platform: Nix/NixOS` (our issues), `scope: bundler`, `status: needs repro`.
- **Fork CI:** workflows on a first-time contributor's PR wait for maintainer approval.
- **Bots:** covector comments the release plan on every PR; Socket Security checks dependencies;
  no AI reviewer, no stale bot.

## 2. Repositories

| Repo | Repository skill | Notes |
|---|---|---|
| tauri-apps/tauri | `tauri-contributing` | core, CLI and bundler; base branch `dev`; nixpkgs `cargo-tauri` and every Tauri app package build with it |
| tauri-apps/tauri-gstreamer-plugin | none yet (covered by `tauri-contributing` section 8) | `gst-plugin-tauri` crate, the `libgsttauriasset` GStreamer plugin the Linux bundler ships (downloaded in tauri-cli 2.13.0, embedded since 2.13.1); base `main`, 2 stars, only maintainer PRs merged so far (one outside PR open since 2026-12-06, tauri-apps/tauri-gstreamer-plugin#6) |
| tauri-apps/plugins-workspace | none yet | official plugins; base `v2`; same CONTRIBUTING and AI policy |
| tauri-apps/wry, tauri-apps/tao | none yet | webview and windowing crates; base `dev`, covector, no own CONTRIBUTING |
| tauri-apps/tauri-docs | none yet | docs site (v2.tauri.app); base `v2` |
