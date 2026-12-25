---
name: aquamarine-contributing
description: Contributing to hyprwm/aquamarine (rendering backend for Hyprland); covers DRM/Wayland backend guidelines, vouch workflow, strict AI disclosure, building on NixOS, and lessons.
disable-model-invocation: true
---

# hyprwm/aquamarine Contribution Workflow

Layer 3 of 3: read `upstream-contributing` and `hyprwm-org` first (as files,
`~/.agents/skills/<name>/SKILL.md`). This skill holds only what is specific to `aquamarine` and wins
where they differ.

Sources of truth: `README.md`, `AGENTS.md` (since 2026-11-18, same text as Hyprland's),
`.github/workflows/{nix.yml,vouch-prs.yml,nix-update-inputs.yml}`, issues #426, #440, #477, #478.
As of 2026-12-25.

## 0. Hard rules that decide the agent's role

- **AI Policy:** Strict `hyprwm` org policy applies. No agent submissions or automated text. Martin writes
  every PR description, issue comment, and review response in his own voice, and commits/pushes from his own
  environment. Detailed AI disclosure required in PR description.
- **Vouch requirement:** Do NOT open PRs without author being on `hyprwm/.github/vouch/VOUCHED.td`, or the
  PR is closed immediately by bot. `kleinbem` is vouched since 2026-11-15 (`hyprwm-org`); still discuss
  patches on related GitHub issues first.
- **PR Titles & Commits:** `<component>: <imperative summary>` (e.g. `drm: re-read possible CRTCs when rescanning connectors`).
  PRs are rebased, not squashed: all 54 commits 2026-11-12 to 12-25 landed without `(#N)`, contributors'
  commits committed by Vaxry, so each commit title must stand on its own (`drm/atomic: ...`, `renderer/sync: ...`).
- **Code style:** Modern C++23, strict formatting matching existing backend code (`clang-format`), no tabs;
  `AGENTS.md` "Style guidelines" and "Core code guidelines" (the list is in `hyprland-contributing`).

## 1. Before starting

- Search open and closed issues and PRs: `gh search issues --repo hyprwm/aquamarine --include-prs <terms>`.
- Check current `main` before proposing DRM diffs: vaxerski's #522 (merged 2026-12-13, 29 commits) closed 23 issues at
  once, #426 (dynamic CRTC reassignment) among them.

## 2. Designing the change

- `src/backend/drm/`:
  - `DRM.cpp`: Connector and CRTC management.
  - Dynamic CRTC mask: Drivers like Apple DCP or Type-C DP-alt-mode controllers can alter `possible_crtcs`
    on hotplug when internal pipelines re-route. `scanConnectors()` refreshes `possibleCrtcs` via
    `drmModeConnectorGetPossibleCrtcs()` since 53e15bb (#522).
  - Mode acquisition on wake: Displays behind Type-C / USB4 docks may connect before reading EDID/modes.
    On hotplug, `recheckOutputs(true)` reconnects an output whose EDID changed since it connected
    (b17d57d, #522).

## 3. Building and validating on NixOS

```bash
nix develop . --command bash -c 'cmake -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j$(nproc)'
```

## 4. Prepared contributions

1. **`drm: re-read possible CRTCs when rescanning connectors`**: done upstream, drop it. The same change
   landed as 53e15bb in #522, which closed `hyprwm/aquamarine#426` on 2026-12-13.

2. **`drm: reconnect an output whose connector gained modes`**: retest on current `main` before proposing it.
   b17d57d (#522) already reconnects when the EDID changed; only modes that appear without an EDID change are
   left (`DRM.cpp` has no check for that on 2026-12-25).
   - Touchpoint: `src/backend/drm/DRM.cpp` inside `CDRMBackend::recheckOutputs()`.
   - Effect: Reconnects output when `conn->status == DRM_MODE_CONNECTED && conn->output && conn->output->modes.empty() && conn->maxMode.x > 0`.
