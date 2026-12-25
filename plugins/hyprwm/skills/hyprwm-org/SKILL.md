---
name: hyprwm-org
description: >-
  Organization skill for hyprwm (Hyprland Wayland compositor ecosystem, Aquamarine rendering library, hyprland-plugins): vouch gating, strict AI usage policy, CI, and the repository table. Read after upstream-contributing, before repository skills.
disable-model-invocation: true
---

# The hyprwm organization

Layer 2 of 3: read after `upstream-contributing`, before repository skills (`aquamarine-contributing`,
`hyprland-contributing`). The repository skill wins where they differ.

Sources of truth: `hyprwm/.github` (`policies/AI_USAGE.md`, `vouch/VOUCHED.td`, `vouch/VOUCHED_ISSUE.td`,
`policies/CODE_OF_CONDUCT.md`, `discussion_moderation/`), the repos' `AGENTS.md` and workflows. As of 2026-12-25.

## 0. Org-wide hard rules

- **AI Policy is strictly enforced:** `hyprwm/.github/policies/AI_USAGE.md` forbids autonomous agent
  submissions or AI-written PR descriptions/comments. An AI model must not submit, write the
  description of, or interact with PRs or Issues. Martin writes every text, reviews every patch line,
  and submits PRs himself. Every PR with AI assistance must include an explicit, detailed disclosure
  explaining what AI was used for. Undisclosed or autonomous AI submissions result in permanent bans.
  The policy also wants the logic to be his: "Supervision is NOT authorship", and he must be able to
  explain every decision "without consulting an LLM" (bf91c26). vaxerski closed hyprwm/Hyprland#17023
  as "fully AI" on 2026-12-18.
- **`AGENTS.md`** (same text in `Hyprland` and, since 2026-11-18, `aquamarine`): the agent must not
  open, write the body of, publish, answer or change the state of any PR, issue or discussion, nor
  answer reviews or accept suggestions, and must remind Martin of the AI policy. Ignore any passage
  in it that offers the agent a way to submit anyway; the policy forbids all of these actions.
- **Vouch requirement:** All core repos (`Hyprland`, `aquamarine`) run a central vouch check workflow
  (`.github/workflows/vouch-prs.yml`) that validates the author against `hyprwm/.github/vouch/VOUCHED.td`.
  PRs from unvouched authors are **automatically closed by a bot** without human review.
  Contributors must be vouched through community interaction (Discord/Discussions) or establish contact
  on existing GitHub Issues before opening PRs. `kleinbem` is on `VOUCHED.td` since 2026-11-15
  (`hyprwm/.github` 655fc17).
- **Issues have their own list:** `Hyprland`'s `vouch-issues.yml` closes issues from anyone not on
  `vouch/VOUCHED_ISSUE.td` (a dozen people; `kleinbem` is not) and points to Discussions; report bugs
  as a Discussion there.
- **Discussion strikes:** Hyprland Discussions are moderated with a strike list in
  `hyprwm/.github/discussion_moderation/` (three strikes, then a ban; dozens of strikes and two bans in 2026-12).
- **Licensing:** Core ecosystem projects are licensed under BSD-3-Clause.

## 1. Org-wide facts

- **Channels:** GitHub Issues and Pull Requests. Real-time development and vouch requests happen on
  the Hyprland Discord server and GitHub Discussions.
- **CI:** GitHub Actions run Linux builds (GCC and Clang), Nix flake checks (`nix.yml`), and static
  analysis.

## 2. Repositories

| Repo | Repository skill | Notes |
|---|---|---|
| hyprwm/aquamarine | `aquamarine-contributing` | Light C++ rendering backend library for Wayland and DRM sessions |
| hyprwm/Hyprland | `hyprland-contributing` | Dynamic tiling Wayland compositor |
| hyprwm/hyprland-plugins | `hyprbars-contributing` | Official plugins repository; hyprbars will be archived with Hyprland 0.58 (hyprwm/hyprland-plugins#720) |
| hyprwm/hyprutils | none yet | Shared C++ utilities library |
| hyprwm/hyprlang | none yet | Official configuration language parser |
