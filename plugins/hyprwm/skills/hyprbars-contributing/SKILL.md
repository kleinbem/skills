---
name: hyprbars-contributing
description: Contributing to hyprwm/hyprland-plugins/hyprbars (official Hyprland window titlebar plugin); covers titlebar rendering, window state, inactive coloring, workspace scoping, and lessons from Omarchy fork.
disable-model-invocation: true
---

# hyprwm/hyprland-plugins (hyprbars) Contribution Workflow

Layer 3 of 3: read `upstream-contributing` and `hyprwm-org` first (as files,
`~/.agents/skills/<name>/SKILL.md`). This skill holds only what is specific to `hyprbars` and wins
where they differ.

Sources of truth: `hyprwm/hyprland-plugins/hyprbars/README.md`, `.github/workflows/{nix-build.yml,nix-ci.yml}`,
`omacom/omarchy-hyprland-titlebars`. As of 2027-01-01.

**hyprbars is ending:** vaxerski on 2026-12-22, dropping #720: "hyprbars will be archived in 0.58 since it
has no purpose after lua decorations". On 2027-01-01 Hyprland 0.58 isn't out (latest v0.57.2) and the repo
isn't archived. Don't start new hyprbars features; titlebar work goes to Hyprland's
own decorations (`hl.decoration.register`, hyprwm/Hyprland#17087, merged 2026-12-08; `hyprland-contributing`).

## 0. Hard rules that decide the agent's role

- **AI Policy:** Strict `hyprwm` org policy applies. No agent submissions or automated text. Martin writes
  every PR description, issue comment, and review response in his own voice, and commits/pushes from his own
  environment. Detailed AI disclosure required in PR description.
- **Vouch requirement:** Author must be vouched before opening PRs on `hyprwm` repositories. `hyprland-plugins`
  has no vouch workflow (only the two nix workflows); `kleinbem` is vouched anyway (`hyprwm-org`).
- **Commits:** Conventional title: `hyprbars: <imperative summary>`. PRs here are still squash-merged with
  `(#N)` (#722, #723 in 2026-11; #725, #729-#731 in 2026-12), so the PR title becomes the commit title.

## 1. Upstream gaps and lessons from Omarchy fork

The Omarchy project maintained an independent fork (`omacom/omarchy-hyprland-titlebars`) adding several
key features that hyprbars lacks (no longer worth upstreaming, now that hyprbars is ending):

1. **Inactive titlebar color (`bar_color_inactive`):** Upstream hyprbars only had one titlebar color for
   all windows. Adding an inactive color distinguishes focused and unfocused windows.
2. **Workspace scoping (`workspace_tag`):** Enabling titlebars only for floating workspaces or specifically
   tagged windows, rather than all windows globally.
3. **Application name resolution:** Parsing desktop entries from `$XDG_DATA_DIRS` to match `StartupWMClass`
   or executable name so titlebars show friendly app names (e.g. "WhatsApp" instead of "web.whatsapp.com").
4. **Button hover highlights and drag-to-restore:** Polished interactive behaviors.

## 2. Our threads

- #722 `hyprbars: fix top edge resize and prevent bar swallowing clicks` (fixes #355) merged 2026-11-15:
  top-edge resize with `resize_on_border` above the bar, clicks through to windows above the bar,
  `m_bCancelledDown` reset and touch-up for button taps. The Omarchy gaps above are still open upstream
  (README of 2027-01-01: `inactive_button_color` only, no inactive bar color or workspace scoping;
  per-window `hyprbars:bar_color` / `hyprbars:title_color` / `hyprbars:no_bar` window rules exist).
