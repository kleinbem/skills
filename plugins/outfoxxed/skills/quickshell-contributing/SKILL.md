---
name: quickshell-contributing
description: Contributing to quickshell (outfoxxed/quickshell); covers QML URL interceptor, QmlScanner, Qt 6.12 singleton resolution, reload deadlock prevention, and NixOS build verification.
disable-model-invocation: true
---

# quickshell Contribution Workflow

Layer 3 of 3: read `upstream-contributing` and `outfoxxed-org` first (as files,
`~/.agents/skills/<name>/SKILL.md`). This skill holds only what is specific to `quickshell` and wins
where they differ.

Sources of truth: `README.md`, `CONTRIBUTING.md`, `HACKING.md`, `.github/pull_request_template.md`,
`.github/workflows/{build.yml,lint.yml}`, issues #1295, #1104, #941 on `quickshell-mirror/quickshell`. As of 2026-12-25
(no upstream commit since 2026-10-22, 9b0f339; 89 PRs open). `CONTRIBUTING.md` "Merge timelines" asks you to
bump a PR that has been ignored for a while.

## 0. Hard rules that decide the agent's role

- **AI Policy (`CONTRIBUTING.md`; the earlier "agent drafts" line here was wrong):** "Change descriptions
  MUST NOT be written by AI. Summarize what you changed in your own words." Changes submitted "without a
  human in the loop such as automated tooling and AI Agents are **strictly disallowed**. Accounts
  responsible ... **will be banned**." Martin writes the PR text and submits; the agent gives him facts as
  notes. AI context may go in a spoiler under his own reasoning (template, "Details and descisions"); no
  other disclosure line is required. He must understand and be able to explain every change.
- **PR template:** "Describe your changes" (no AI), "Details and descisions", "Open concerns",
  "Participation" (say he wants to stay involved). One self-contained change per PR; PRs that depend
  on unmerged ones are drafts.
- **Commits:** `scope: commit` (`HACKING.md`), scope as used historically (`core`, `service/mpris`,
  `launch`), e.g. `core: avoid synchronous directory scan during URL interception`; fold
  fixups into the commit they fix, or maintainers squash. User-visible changes go into `changelog/next.md`.
- **Code style:** Modern C++20/C++23 with Qt6; `just fmt` (clang-format) and `just lint-changed` after
  `just configure debug -DNO_PCH=ON -DBUILD_TESTING=ON` (`HACKING.md`); CI runs `build.yml` and `lint.yml`.

## 1. Before starting

- Search open and closed issues on `quickshell-mirror/quickshell`.
- Issue #1295 documents that `qs.*` imports resolve singletons to their `QQmlType` object rather than
  instantiating the singleton instance under Qt 6.12.

## 2. Designing the change

- **URL Interceptor & Scanner (`src/core/qsintercept.cpp`, `src/core/scan.cpp`):**
  - Do NOT perform blocking or synchronous filesystem scans (`scanDir()`) inside `QsUrlInterceptor::intercept()`.
    Qt may invoke `intercept()` concurrently from both the GUI and QML loader threads; concurrent or recursive
    `scanDir()` calls cause data races, use-after-free crashes, and engine deadlocks during plugin reloads
    (`Local plugin changed, reloading`). Upstream's `intercept()` doesn't scan. Omarchy's `load_qtquick_611.patch`
    does, because external plugins need it; there the fix is a lock (omacom/omarchy-pkgs#1667), not dropping
    the scan (our #2588, closed 2026-12-24).
  - Singletons under Qt 6.12: When intercepting QML modules via `qs:@/...`, ensure singletons are properly
    registered with the QML engine's singleton provider mechanics rather than resolving only as type definitions.

## 3. Building and validating on NixOS

```bash
nix build .#quickshell
```
Or test via `checks.omarchy-ux` in `nix-omarchy`.
