---
name: hyprland-contributing
description: Contributing to hyprwm/Hyprland; covers compositor protocol lifecycle, monitor management, vouch gating, strict AI disclosure, building on NixOS, and lessons.
disable-model-invocation: true
---

# hyprwm/Hyprland Contribution Workflow

Layer 3 of 3: read `upstream-contributing` and `hyprwm-org` first (as files,
`~/.agents/skills/<name>/SKILL.md`). This skill holds only what is specific to `Hyprland` and wins
where they differ.

Sources of truth: `README.md`, `AGENTS.md` (`CLAUDE.MD` repeats it), `docs/ISSUE_GUIDELINES.md`,
`.github/pull_request_template.md`, `.github/workflows/{ci.yaml,nix-ci.yml,commit-title-check.yml,vouch-prs.yml,vouch-issues.yml}`,
`codeowners.toml`, issues #15635, #8545, #9230 (no `CONTRIBUTING.md`; the wiki's PR guidelines). As of 2026-12-25.

## 0. Hard rules that decide the agent's role

- **AI Policy:** Strict `hyprwm` org policy applies. No agent submissions or automated text. Martin writes
  every PR description, issue comment, and review response in his own voice, and commits/pushes from his own
  environment. Detailed AI disclosure required in PR description.
- **Vouch requirement:** Do NOT open PRs without author being on `hyprwm/.github/vouch/VOUCHED.td`, or the
  PR is closed immediately by bot. `kleinbem` is vouched since 2026-11-15 (`hyprwm-org`); still discuss
  patches in a Discussion first.
- **Issues:** `vouch-issues.yml` closes issues from anyone not on `VOUCHED_ISSUE.td` (Martin isn't);
  bugs and proposals go to Discussions (`hyprwm-org`).
- **Commits land one by one:** since mid-November 2026 PRs are rebased onto `main` by a maintainer
  instead of squashed (none of the 354 commits 2026-12-01 to 12-25 carries `(#N)`), so
  every commit title counts. `commit-title-check.yml` (#17006, ready PRs only since #17081) comments
  when a title isn't `area/component: description` or `area: description`: component
  (usually the first directory under `src/`) not starting with an uppercase letter, at most two
  slashes, at most 72 characters, start with the action (e.g. `protocols/core: keep removed wl_output
  globals alive for binds`). Several components work as `a, b, c: description` (#17285). The PR title
  isn't checked.
- **Include layering:** CI runs `scripts/checkLayering.py` (#17286, 2026-12-20): a file in `src/` may
  include only its own or a lower layer. Fix a new violation by moving the code, a forward
  declaration or a signal; `--accept-new` only when it's really needed. A violation you fixed must be
  dropped from the baseline with `--update`, or the check fails too.
- **Code style:** Modern C++23, formatting via project `.clang-format`, no tabs; `AGENTS.md`
  ("Style guidelines", "Core code guidelines"): single-line `if`/`else` without braces, `static`
  instead of anonymous namespaces, guards (`if (!cond) continue;`), `CClass`/`SStruct`/`IIface`,
  `m_` members, hyprutils `SP`/`WP`/`UP` and `rc`/`sc`/`cc` casts instead of raw pointers and C
  casts, no `using namespace std;`, no uninitialized primitives, tests in `tests/` or `hyprtester/`
  where they can run; a config option change needs a separate wiki PR.

## 1. Before starting

- Search open and closed issues and PRs: `gh search issues --repo hyprwm/Hyprland --include-prs <terms>`.
- #15635 (mass client crashes on monitor disconnect, no `wl_output` global grace period) was closed by the bot
  because issues are restricted, not because it's fixed; a user reports it on 0.57.0 (2026-11-11). Raise it
  in a Discussion.

## 2. Designing changes in the compositor

- **Rebase old patches first:** `src/managers/` is gone since #17240 (2026-12-14); each manager has its own
  directory and namespace, and the `g_p...` globals became getters (`g_pHyprRenderer` is `Render::renderer()`).
- **Protocol lifecycle (`src/protocols/core/Output.cpp`, `src/protocols/ProtocolManager.cpp`):**
  - When `wl_global_remove` is called for a removed output, in-flight `wl_registry.bind` requests from clients
    are still in transit. Destroying the global immediately causes a fatal protocol error:
    `global wl_output (N) is unavailable`, fatally killing Xwayland, portals, and client applications.
  - Mitigation: Do not destroy the global immediately. Keep defunct output globals alive for a 5-second
    grace timer (matching wlroots) so in-flight binds succeed against an inert resource. Because clients
    (for example after sleep) can still send `wl_registry.bind` after the timer expires, also consider
    acknowledgement-based global removal with separate handling for clients that cannot acknowledge removal.
- **Monitor rules (`src/config/shared/monitor/`):**
  - `CMonitorRule::compare()` must include `m_vrr` so VRR adjustments count as a soft mismatch triggering
    re-application on config reload.
  - In `CMonitorRuleManager::ensureMonitorStatus()`, invoke `ensureVRR(m)` for refreshed monitors so the
    new VRR rule takes effect without requiring multiple reloads.
- **EGL Teardown (`src/render/OpenGL.cpp`):**
  - In `CHyprOpenGLImpl::~CHyprOpenGLImpl()`, release context with `eglMakeCurrent` and invoke `eglReleaseThread()`
    before `eglTerminate()` to avoid NVIDIA driver crash on shutdown.

## 3. Building and validating on NixOS

```bash
nix build .#hyprland
```
Or with development nix shell from the repo root.
