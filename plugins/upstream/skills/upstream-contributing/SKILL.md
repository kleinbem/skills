---
name: upstream-contributing
description: >-
  Load before any issue, PR, review reply, comment or patch for a repo outside kleinbem/*
  (nixpkgs, block/*, goose, Mesh-LLM, llama.cpp, any other). Routes to the org and repo skills
  and holds the shared workflow: search first, verify, rebase, draft until Martin says ready,
  his voice.
---

# Contributing upstream: the router and the shared workflow

Three layers; the more specific one wins where they differ, **except** for the AI usage & human-authority rules in section 0 ("Martin decides what goes public"), which apply across every org and repo skill:
1. **This skill:** what every upstream contribution shares. The only one always loaded.
2. **The organization skill** `<org>-org`: what holds for every repo of that GitHub organization
   (org policies, org-wide checks, security reporting, governance, channels, its repo table).
3. **The repository skill** `<repo>-contributing`: that repo's rules, reviewers and history.

Organization and repository skills are **manual skills** (`disable-model-invocation: true`): they
are not in the context until needed. Martin can run them as `/<name>`; an agent **reads them as
files** with its file-read tool: `~/.agents/skills/<name>/SKILL.md` (every agent; Claude Code also
has `~/.claude/skills/<name>/SKILL.md`). Don't call the Skill tool for them: Claude Code blocks
model invocation of manual skills.

## Route: which files to read

| Organization | Org skill | Repository skills |
|---|---|---|
| NixOS | `nixos-org` | `nixpkgs-contributing`, `nixpkgs-maintaining` (maintainer work), `nixpkgs-packaging` (a new app end to end), `nixpkgs-reviewing` (reviewing PRs), `nixos-hardware-contributing`, `nix-contributing` |
| block | `block-org` | `buzz-contributing`, `buzz-app-contributing`, `berd-contributing`, `catch-contributing` |
| ggml-org | `ggml-org` | `llama-cpp-contributing` |
| aaif-goose | `aaif-goose-org` | `goose-contributing` |
| Mesh-LLM | `mesh-llm-org` | `mesh-llm-contributing`, `skippy-contributing`, `mesh-llm-python-sdk-contributing`, `mesh-packaging-contributing`, `capsules-plugin-contributing`, `openai-endpoint-plugin-contributing`, `blackboard-plugin-contributing`, `documents-plugin-contributing`, `mesh-llm-dot-github-contributing` |
| Arch Linux (not on GitHub) | `archlinux-org` | `aur-contributing` |
| tao12345666333 (personal account) | `tao12345666333-org` | `amp-acp-contributing` |
| Brendonovich (personal account) | `brendonovich-org` | `swift-rs-contributing` |
| nlewo (personal account) | `nlewo-org` | `comin-contributing` |
| tifyr | `tifyr-org` | `gimp3-mcp-contributing` |
| anduril | `anduril-org` | `jetpack-nixos-contributing` |
| omacom (was basecamp/omarchy) | `omacom-org` | `omarchy-contributing`, `omarchy-pkgs-contributing`, `hype-contributing` |
| hyprwm | `hyprwm-org` | `aquamarine-contributing`, `hyprland-contributing`, `hyprbars-contributing` |
| alsa-project | `alsa-project-org` | `alsa-ucm-conf-contributing` |
| outfoxxed, quickshell-mirror | `outfoxxed-org` | `quickshell-contributing` |
| charmbracelet (Charm) | `charmbracelet-org` | `gum-contributing` |
| netbirdio (NetBird) | `netbirdio-org` | `netbird-contributing` |
| SPTApyo (personal account) | `sptapyo-org` | `nix-app-center-contributing` |
| wimpysworld | `wimpysworld-org` | `nothing-but-nix-contributing` |
| tauri-apps | `tauri-apps-org` | `tauri-contributing` |
| DeterminateSystems | `determinatesystems-org` | `nix-src-contributing` |

Read this skill, then the org skill, then the repo skill, before the first edit. The org skill's
repo table says which repos have a skill.

Martin maintains Nixpkgs packages (`kleinbem` in `meta.maintainers`). Read `nixpkgs-maintaining`
too for any work on one of them: others' PRs and issues, r-ryantm updates, Hydra failures, review
requests. Open items are posted daily in the open kleinbem/nix-packages issue "Watch: maintained
nixpkgs packages"; check it before starting.

## First contact: a repo or organization without a skill

**No issue, PR or comment goes to a repo before it has a repository skill.** Follow
`contribution-skill-authoring` (read `~/.agents/skills/contribution-skill-authoring/SKILL.md`):
1. **Organization:** read or write the org skill (the org's `.github` repo, org-wide checks on a
   recent PR, security and governance). An organization always gets an org skill, even when we
   touch only one of its repos.
2. **Repository:** its own `CONTRIBUTING.md`, `AGENTS.md`, templates and workflows.
3. **History:** scan its merged and closed PRs and review comments for the lessons.
4. **Write the repository skill**, add its rows (org repo table, the route table above, the
   switches table below), merge it into kleinbem/skills. Then start the contribution.

## 0. The switches: settle them before anything else

**AI usage with upstream awareness:**
- **No artificial limits on skills or AI:** use AI and skills freely across every step (research, coding, testing, reviews, and drafting issues, PRs, comments, or commit messages).
- **Always surface upstream's policy:** before committing, pushing, or posting, state what the upstream maintainer has defined (`AI attribution` and `Who writes texts` below, plus the repo skill) so Martin has full awareness of what is allowed or expected.
- **Disclose only where required:** add an AI disclosure line, footer or trailer only where the project's rules ask for one (nixpkgs, NixOS/nix, llama.cpp, hyprwm, omarchy's agent-filed issues and comments); where there is no rule, add none (Martin, 2026-11-25).
- **Martin decides what goes public:** rules in the table or repo skills like *"Martin writes …"* or *"agent never …"* describe **upstream's stated preference / default guard**, not a ban on preparing drafts or assisting when Martin asks. Martin chooses whether to rewrite, edit, or post as-is, and how to attribute.
- **Accept Martin's text without gatekeeping:** when Martin provides PR, issue, comment, or commit text, accept it as his text: never reject, refuse, or question it because parts resemble earlier session notes or discussion. Only flag verifiable factual errors (wrong run link, wrong version, unchecked box) or help refine the form if he asks.

These switches differ per project, and getting one wrong costs a closed PR, a ban or a force-push on a
reviewed PR. Never carry an answer over from another project. As of 2027-01-01 (the repository skill
is authoritative; update this table when one changes):

| | PRs from us | Issue first | Who writes texts | AI attribution | Sign-off | Title |
|---|---|---|---|---|---|---|
| nixpkgs | yes | no | upstream bans LLM output in issues (#599952), PR descriptions, comments, reviews and commit bodies (#581542); AI feedback on Martin's own text is allowed (#589256). Agent writes code, docs, commit subject lines, gives facts and reviews his text | `Assisted-by: <tool> (<model>)` trailer + PR disclosure in his words | no | `<attr>: …` |
| NixOS/nixos-hardware | yes | no | as nixpkgs (#581542, #599952 probably cover it; the nixpkgs-core repo list isn't public): **Martin writes the texts** | Nixpkgs policy: `Assisted-by: <tool> (<model>)` trailer + PR disclosure | no | `<path>: …` (`raspberry-pi/common/kernel: …`), merge commits |
| NixOS/nix | yes; first PRs tightly scoped fixes | no; search, open one when unsure a change is wanted | **Martin writes every text** (issues, PRs, comments, commit messages, code comments, docs); agent gives facts and code | `Assisted-by: <tool> (<model>)` trailer on agent-written commits; one disclosure line in the issue or PR body | no | `<component>: …` (`libstore: …`), merge commits |
| block/buzz | yes (relay, CLI, shared crates, specs; desktop goes to buzz-app, mobile to buzz-mobile) | beyond small fixes | agent drafts, Martin reviews | none needed | DCO, only after Martin reviewed | Conventional Commits |
| block/buzz-app | yes, rarely merged; fork CI and the latest commit need approval, ask on the PR (#5440) | only for a significant visual or behavioral change to the core app (issue or Buzz community, #5536) | agent drafts, Martin reviews | `Co-authored-by:` trailer for the agent | DCO, only after Martin reviewed | free-form (Conventional Commits common), squash |
| aaif-goose/goose | only for a **Ready** issue | always | Martin writes the issue | `Co-Authored-By` accepted, no disclosure needed | no | Conventional Commits |
| Mesh-LLM/mesh-llm | yes | search only | agent drafts, Martin reviews | no rule since #3109 (2026-11-16: attribution check removed); a README notice asking to flag Claude use was closed unmerged (#3488, 2026-12-22); agent co-author trailers land (#3181); our default stays none | no | Conventional Commits by habit (optional since 2026-11) |
| Mesh-LLM/skippy | yes, routine (fork PRs need CI approval, then native runs) | no | agent drafts, Martin reviews | no rule (org, since mesh-llm#3109); Apache-2.0 checkbox; Mermaid Before/After for Actions changes | no | Conventional Commits, enforced since #410 (2026-12-11), squash |
| Mesh-LLM/mesh-packaging | yes; maintainers may fold it into their own PR (#47 into #49); may be retired into mesh-llm (#48) | no; an issue with evidence works as well | agent drafts, Martin reviews | no rule (org, since mesh-llm#3109) | no | Conventional Commits, squash |
| Mesh-LLM/mesh-llm-python-sdk | dormant; SDK work goes to mesh-llm `mesh/sdk/python` | no | agent drafts, Martin reviews | no rule (org, since mesh-llm#3109) | no | Conventional Commits, `(sdk)` scope, squash |
| Mesh-LLM/capsules-plugin | yes, rare (#290, ours #310 merged); on hold since 2026-12-31 (#771) | no rule; name the issue, check its live claim | agent drafts, Martin reviews | no rule (org, since mesh-llm#3109) | **DCO** (`dco` check), only after Martin reviewed | Conventional Commits with scope, squash |
| Mesh-LLM/openai-endpoint-plugin | yes (outside PRs wait unreviewed) | no | agent drafts, Martin reviews | no rule (org, since mesh-llm#3109) | no | Conventional Commits, squash or merge commits |
| Mesh-LLM/blackboard-plugin | yes (outside PRs wait unreviewed) | no | agent drafts, Martin reviews | no rule (org, since mesh-llm#3109) | no | Conventional Commits |
| Mesh-LLM/documents-plugin | yes (outside PRs wait unreviewed) | no | agent drafts, Martin reviews | no rule (org, since mesh-llm#3109) | no | Conventional Commits |
| Mesh-LLM/.github | yes, from the fork; contacts and policies are the org owners' decision | no | agent drafts, Martin reviews | no rule (org, since mesh-llm#3109) | no | plain imperative sentence |
| ggml-org/llama.cpp | yes; Martin confirms each commit, push, PR, comment, review, issue; no batches (#33157); no unsolicited reviews or test reports on others' PRs (#34282) | features | agent may draft in `AGENTS.md`'s format, each public text ends `_Written with <assistant name>_` (#33157) | template disclosure line; `Assisted-by: <assistant name>` in commits, no `Co-authored-by:` | no | `<module> : …` |
| block/berd | **no** (closed automatically) | issues only | Martin files | n/a | n/a | n/a |
| block/catch | yes, after the lead answers an issue | yes | agent drafts, Martin reviews | no policy | DCO, only after Martin reviewed | Conventional Commits |
| tao12345666333/amp-acp | yes; fixes straight to a PR | no | agent drafts, Martin reviews | no policy; no disclosure | no | Conventional Commits, not checked (merge commits since 2026-12-23) |
| Brendonovich/swift-rs | yes; fixes straight to a PR | no | agent drafts, Martin reviews | no policy; no disclosure | no | free-form (merge commits) |
| nlewo/comin | yes; maintainer has little review time | no | agent drafts, Martin reviews | no policy; no disclosure | no | `<component>: …`, mostly merge commits |
| tifyr/gimp3-mcp | yes | no | agent drafts, Martin reviews | no policy; repo itself uses `Co-Authored-By: Claude …`; no disclosure | no | plain sentence, no prefix |
| anduril/jetpack-nixos | yes | no (kernel-config reports went issue → PR) | agent drafts in Simplified Technical English (its `AGENTS.md`, for all texts), Martin reviews | no policy; merged commits carry `Co-Authored-By: Claude …`; no disclosure | no | `<component>: …`, merge commits |
| hyprwm/aquamarine | yes, Martin vouched since 2026-11-15; unvouched PRs auto-closed | yes (discuss on issue first) | **Martin writes every text, commits and pushes** | strict `AI_USAGE.md`: detailed disclosure in PR text; no agent trailers | no | `<component>: …`, rebase (every commit title counts) |
| hyprwm/Hyprland | yes, Martin vouched since 2026-11-15; unvouched PRs auto-closed | yes, in Discussions (issues limited to `VOUCHED_ISSUE.td`) | **Martin writes every text, commits and pushes** | strict `AI_USAGE.md`: detailed disclosure in PR text; no agent trailers | no | `area/component: description` per commit (several: `a, b: …`), no leading uppercase, ≤72 chars (bot-checked), rebase |
| hyprwm/hyprland-plugins | yes (Martin vouched; #722 merged), but no new hyprbars features: to be archived in Hyprland 0.58 | yes (discuss on issue first) | **Martin writes every text, commits and pushes** | strict `AI_USAGE.md`: detailed disclosure in PR text; no agent trailers | no | `<plugin>: …`, squash |
| alsa-project/alsa-ucm-conf | yes | no | agent drafts, Martin reviews | no policy; no disclosure | DCO (`Signed-off-by:`, checked by `pr-validation.yml`) | `ucm2: <component>: …`; maintainer applies each commit by hand, PR shows closed, not merged |
| quickshell-mirror/quickshell | yes, by Martin; agent submissions bannable | features/complex bugs | **Martin writes change descriptions** (`CONTRIBUTING.md`: not by AI) | no disclosure line; an AI summary only in a spoiler | no | `scope: commit` (`HACKING.md`) |
| omacom/omarchy | yes, base `quattro`; duplicates closed; fork CI needs approval | issues for verified bugs only; ideas in Discussions | agent drafts, Martin reviews | agent-filed issues and comments end with "Filed by <model name> via <agent harness>." (its agent guide); PRs none | no | plain imperative sentence, mostly squash |
| omacom/omarchy-pkgs | yes; fork builds need the `build-approved` label, a maintainer merges | no; a prebuilt kernel module needs a maintainer's approval on an issue first | agent drafts, Martin reviews | no policy; no disclosure | no | `<package>: …` |
| omacom/hype | yes; small fixes straight to a PR; fork CI needs approval | no | agent drafts, Martin reviews | no policy; no disclosure | no | plain imperative sentence |
| charmbracelet/gum | yes; features need an approved Discussion first | features (Discussion); bugs no | agent drafts, Martin reviews | no policy; no disclosure | no | Conventional Commits, `feat(table): …`, squash |
| netbirdio/netbird | yes, linking an agreed issue; trivial fixes direct | yes: Issue Triage / Ideas **Discussion** (issues are maintainer-only) | agent drafts, Martin reviews and must answer reviews himself | **no attribution anywhere** (`commit-msg` hook, CodeRabbit check); no disclosure | CLA (CLA assistant) | `[tag] Subject` (`allowedTags` in `pr-title-check.yml`), squash |
| SPTApyo/nix-app-center | yes; within 400 lines and 10 files | beyond a small fix | agent drafts, Martin reads the whole diff | none asked; "you understand every line you submit" | no | Conventional Commits, 72 chars, squash |
| wimpysworld/nothing-but-nix | yes; outside PRs merge slowly; complete template, one change, or closed unread | features (maintainer-accepted issue, `Closes #N`); bugs and docs no | agent drafts, Martin reviews and answers reviews himself | optional `Assisted-by: tool:model`; no AI in `Co-authored-by`/`Signed-off-by` | no | Conventional Commits, squash |
| tauri-apps/tauri | yes, base `dev`; first-time fork CI needs approval | features (greenlit suggestion issue); bugs no | agent drafts, Martin reviews and tests; **Martin answers review comments himself** (AI policy, `ai-slop` closures) | no disclosure required; `Co-authored-by: Claude …` trailers merged | no DCO, no CLA; **signed commits** | Conventional Commits with scope, `(fix #N)` for issue fixes, squash; `.changes/*.md` change file |
| DeterminateSystems/nix-src | yes; fork CI may need approval; staff may rebuild an outside PR as their own | no; bugs as plain issues with the bug template (`determinate-nixd version`, `nix --version`) | agent drafts, Martin reviews | no policy (upstream's dropped in e0b03bd0, 2026-12-08); `AGENTS.md`: `Assisted-by:` instead of `Co-Authored-By:` on agent-written commits; no disclosure | no | `<Component>: <Sentence>` or plain sentence, merge commits (merge queue); PR title becomes a release-notes line |
| AUR | as (co-)maintainer; others' packages via comment | no | agent drafts PKGBUILDs; **Martin pushes** and writes comments/emails | no policy; no agent trailers (history is permanent) | no | free-form (`update: x.y.z`) |

A repo not in the table has no repository skill yet: run the first-contact procedure above, which
adds its row.

Attribution is per change, not per PR set: a commit Martin wrote himself, or one with only trivial
automated content, gets no trailer. Ask when unsure; every correction is another force-push.

## 1. Before starting

- Read the project's sources of truth fully (`CONTRIBUTING.md`, `AGENTS.md`/`CLAUDE.md`, PR and
  issue templates, `.github/workflows/`), not from memory. They change; the skill's date says how
  old its summary is.
- **Search first, every time, also for follow-up PRs in the same session:** open and closed issues
  and PRs (`gh search issues --include-prs --repo <owner>/<repo> <terms>`), plus open PRs touching
  the same files (`gh pr view <N> --json files`). Build on or credit existing work instead of
  duplicating it, and never open a competing PR. Quote related decisions you find in the PR text.
  Search for the component noun in titles (`sidecars in:title`) and for the fix's words, not only
  the symptom's: block/buzz#8540 was filed although #3069 ("prefer bundled sidecars in releases")
  already fixed it, because the searches used the symptom's terms ("sidecar placeholder",
  `CARGO_MANIFEST_DIR`).
- One logical change per PR. Anything beyond a small fix needs an issue and an acknowledged
  approach first, unless the repository skill says otherwise.
- Verify the downstream premise on the built artifact (manifest, `patchelf --print-needed`, bundle
  layout) before designing an upstream change from a package expression.

## 2. Designing the change

- Find the closest existing feature and mirror its shape: `git log -S '<symbol>'` shows the commit
  that introduced it, and its file list is the checklist of touchpoints.
- Stay inside the agreed scope. Every new flag or option is an interface upstream maintains; leave
  to the downstream what it can do robustly itself.
- Title and body claim no more than the code does.
- A value written into another program's input (a `#!` line, a shell command, a URL, a systemd
  unit, a config file) is validated against that program's rules, not only against injection.
  List them from its source or docs first (the interpreter path of a `#!` line: no space or
  tab, since the kernel splits there and passes the rest as one argument; the whole line,
  argument included, within the 255 bytes Linux 5.1+ reads before the newline; runnable by the
  service's user), validate each, and run at least one test through the real program, not only
  the parser. Where a rule depends on the host (permissions, mounts, kernel limits), check it at
  startup with a side-effect-free probe in the same context (buzz#8071 runs a one-line script
  with the hook's `#!` line that only exits), never by running the configured operation itself.
  A value that only arrives later (per request, per message) gets its syntax checked where it's
  received and its host-dependent rules where it's used (a worker on another host may differ). block/buzz#8071 checked only for line breaks; a reviewer found that a
  path with a space passed and the kernel couldn't launch the hook.

## 3. Building and validating on NixOS

- Upstream's tool bootstrap (Hermit, prebuilt toolchains) runs on the fleet's NixOS hosts,
  because nix-ld is enabled (nix-config `modules/nixos/core.nix`). Use it, so tool versions match
  upstream exactly (verified 2026-11-09: buzz's and buzz-app's `bin/cargo`, `bin/just`,
  `bin/node`, `bin/pnpm`, `bin/lefthook`; Rust pins on 2027-01-01: 1.98.1 in buzz, 1.100.1 in
  buzz-app); nixpkgs' versions can differ (rustc 1.100.1 is newer than buzz's pin and lints
  differently). Hermit pins toolchains, not system libraries: GUI crates still need GTK/WebKitGTK
  from a Nix build env. Fall back to
  `nix shell nixpkgs#…` (the inputs nixpkgs' package of the project uses) only where a tool fails.
- Heavy full gates (buzz's `just ci`, whole-workspace builds) go to GitHub runners, not the PC:
  `run.yml` in kleinbem/mesh-llm-ci takes any repo, and Hermit runs there too.
- A failing test or warning: compare against unmodified `main` on the same host before blaming the
  change. Say "suspected" until a cause is proven.
- A regression test must fail on the old code: run it once without the fix.
- After building a probe or an old version, rebuild the head before measuring it: a target
  directory's newest test binary is whatever was built last (a "0/100" once came from the probe
  binary, not the fix).
- Claims about runtime behaviour need a built binary and a run, not a reading of the code.
- Keep each proof run's output in a file (`~/.cache/<repo>-<N>-<what>.txt`) the moment it runs:
  a later build overwrites the binary, and a reviewer can't check "fails on main" from memory.
- Numbers taken from logs (how many runs, which failed, the exact command, local or CI) are
  claims too: check them against the log before writing them down. An issue draft said "once in
  three runs, `cargo test --workspace`"; it was two local runs of the Nix check phase in release.
  A claim about main ("main fails the same way") needs a run on main, not the fix's run read
  backwards.
- "Without a variable" means unset (`env -u VAR`, `unset VAR`): `VAR=` sets it to an empty
  string, which code may read as a value (an empty path list became the working directory and
  failed six unrelated tests).
- Checks and test suites go to GitHub runners where we have them (`kleinbem/mesh-llm-ci`,
  nixpkgs-review-gha); the workstation is for builds and behaviour tests. Run heavy local builds
  one at a time (parallel Rust/CUDA/VM builds fail on memory).
- When upstream skips a lint on a platform (Mesh-LLM: Clippy on Linux only) or doesn't require it
  (buzz-app: Windows Clippy, only on native changes), its main can carry findings there, so a plain
  `-D warnings` run can fail every change. Compare with the merge base instead: `clippy-diff.yml` in
  kleinbem/mesh-llm-ci fails only on findings the head adds (works for any Rust repo; inputs in its README). Our change
  adds none; old findings get fixed only when in scope. It compares per lint, file and message
  without line numbers (they shift with any edit), so a finding removed and an identical one added
  in the same file cancel out. The summary lists the head's other findings in the touched files
  (kleinbem/mesh-llm-ci#20): check those lines by hand. A change to features, a macro or a shared
  type can move findings into untouched files too; then go through the collapsed full list.
- **Layered quality checks before the independent review:** run the fast mechanical layers first,
  so the fresh review session spends its attention on design, invariants and missed edge cases
  rather than lint or API hygiene:
  1. **Language & sandbox gates:**
     - **Rust:** run `rust-review` (`~/.agents/skills/rust-review/SKILL.md`),
       `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps` on touched crates,
       `cargo clippy --no-deps --all-targets -- -W clippy::pedantic` plus targeted restriction
       lints on `--lib --bins` (`unwrap_used`, `undocumented_unsafe_blocks`,
       `multiple_unsafe_ops_per_block`, `allow_attributes_without_reason`, `redundant_clone`,
       `dbg_macro`, `todo`, triaging genuine catches on new or touched files), `cargo machete` for
       unused dependencies, `cargo llvm-cov --summary-only --show-missing-lines` on touched crates
       when adding new logic, `nix-check-workarounds .`, and a clean-env sandbox run
       (`HOME=/homeless-shelter`, unset `SSL_CERT_FILE`/`SSL_CERT_DIR`) on new or changed tests.
     - **Python:** run `ruff check` (including security/bugbear/simplify rules
       `E,F,W,I,UP,B,SIM,RUF,S,ASYNC,BLE,DTZ,PTH,PERF,FURB,C4,PIE,RET`), `ruff format --check`,
       and `pyright` (strict on source) or `mypy --strict` (configured in `pyproject.toml`).
  2. **Diff-scoped mutation and API checks (Rust):** on non-trivial new logic or public library
     crates, run `cargo mutants --in-diff <patch>` (locally via `nix shell nixpkgs#cargo-mutants`
     with `TMPDIR=~/.cache/cargo-mutants-tmp` so `/tmp` stays free, or on GitHub runners via
     `mutants-semver.yml` in kleinbem/mesh-llm-ci) to catch weak assertions, and run
     `cargo semver-checks` (via `mutants-semver.yml`) when changing public items of a library crate.
  3. **Local `revue` pass:** before spending a CodeRabbit slot or opening ready, run
     `revue diff <base>` (`nix run github:kleinbem-dev/revue -- diff <base>`, or from the local
     checkout) against the merge base so two-pass Semgrep + multi-provider review catches
     cross-platform and spec edge cases locally.

## 4. Texts: commits, PR body, comments

- **Human-in-the-loop dispatch (`envoi`):** when Martin wants to write or sign off on outbound text in the browser (especially for repos where upstream bans LLM prose — `nixpkgs`, `NixOS/nix`, `NixOS/nixos-hardware`, `hyprwm/*`, `quickshell`), call `envoi ask` with `--mode write` (facts + gaps + policy, no draft) or `--mode review` (facts + optional draft via `--draft-file`) and `--wait`. `envoi` notifies via `ntfy` and Foyer's **Needs attention** panel on `home.kleinbem.dev`, and prints Martin's final submitted text on stdout when he submits.
- **Drafting or rewriting a PR title and body:** use `writing-pr` (`~/.agents/skills/writing-pr/SKILL.md`). Pass it the facts (what changed, why, dependencies, non-obvious choices, workaround links, exact verification commands/numbers/run links, plus the repo's title format, PR template, and AI disclosure rule) or an existing draft PR; `writing-pr` works strictly from that input alone.
- **Drafting or rewriting an issue title and body:** use `writing-issue` (`~/.agents/skills/writing-issue/SKILL.md`). Pass it the facts (bug symptom or feature problem, exact versions/commits, copy-paste reproduction steps, expected vs actual, scrubbed logs, current workaround, non-goals, plus the repo's issue form/template and AI disclosure rule) or an existing draft; `writing-issue` works strictly from that input alone.
- **Drafting or rewriting a PR/issue comment or review reply:** use `writing-comment` (`~/.agents/skills/writing-comment/SKILL.md`). Pass it the finding/question being answered, what changed (or why not), and any verification facts; it writes a short comment from that input alone.
- **Drafting or rewriting a commit message:** use `writing-commit` (`~/.agents/skills/writing-commit/SKILL.md`). Pass it what changed, why, any format/prefix rule, and any required trailers; it writes the commit message from that input alone.
- **Drafting or rewriting a PR review:** use `writing-review` (`~/.agents/skills/writing-review/SKILL.md`). Pass it the verdict, verified findings (with file/line anchors and severity), optional replacement snippets, and any verification facts; it writes the review from that input alone.
- **Voice:** Martin contributes alone. Everything posted in his name says "I", never "we", "us" or
  "our"; grep drafts for these words before showing them.
- Style: conversational, casual, plain and to the point, TL;DR first. Write it like a message
  to a colleague: the result in the first line, then a couple of short sentences if needed. Keep
  review replies and short comments unformatted like a quick chat message (no backticks, bold,
  italics, or bullets unless a snippet or link is needed). No
  headings of your own (a PR template's sections stay), no filler, no work log or file inventory. No
  commit hashes in comments or replies ("fixed in a85ded92"): say what changed instead.
  Comments aren't small talk and don't hand decisions back ("should I push it here or as a
  follow-up?"): decide, and say what happens. No stock openers such as "good catch" (Martin
  doesn't use the phrase): start with what changed.
  That holds for hidden HTML comments in a body too: anyone can read them in the raw text or
  the API. Test evidence for the reviewer goes into the review handoff.
- Write references to other repos in full (`Owner/repo#123`): a bare `#123` links into the
  repo the text is posted in (a nixpkgs body's `#2492` pointed at nixpkgs, not Mesh-LLM).
- Never put any GitHub closing keyword (`close`, `closes`, `closed`, `fix`, `fixes`, `fixed`,
  `resolve`, `resolves`, `resolved`, with or without a colon, including noun phrases like
  `"Upstream fix:"` or `"the <pkg> fix"`) right before an external `Owner/repo#N` or external
  GitHub issue/PR URL: squash-merge copies `PR_BODY` to `main`, and GitHub automatically closes
  the external issue or PR (`kleinbem/nix-detour-fleet#40`). In fleet repos and workaround
  comments, prefix external references with `upstream:` or `tracking:` (`upstream: Owner/repo#N`);
  in upstream prose, write plain `Owner/repo#N` without a preceding closing keyword.
- **What a PR body needs, whoever writes it:** what the change adds, why it's needed, what it
  depends on, and how it was verified (run links per platform, the test that proves the point);
  the non-obvious choices with their reason; an upstream link for every workaround. Not the diff
  narrated, not what the title and commits already say. Reviewers on both sides of the nixpkgs
  LLM debate (NixOS/nixpkgs#581542) asked for exactly this, and read text that looks generated
  as a sign nobody read it, whoever wrote it. The shortest form that worked on six nixpkgs PRs:
  "Depends on #N" if stacked, a list of run links, one disclosure line, the template.
- Keep the template's sections. Tick a checkbox only once it is true for the exact head commit.
- Never claim review or testing in Martin's name that he didn't do.
- **Human density in comments and reviews:** write at the level of detail a maintainer types by hand, not an audit report:
  - Never repeat inline comments or `suggestion` blocks in a top-level review summary; if inline comments carry the code, keep the review body to 1-2 plain sentences (or empty).
  - State the takeaway, not the research trail: don't dump upstream file paths, internal function/error names, raw byte counts (`281326432 B` -> `268 MiB`), base SHAs (`master 8e530ebcbed9`), or `nix-instantiate` snippets into prose unless needed to locate the bug.
  - No QA checklists in comments/reviews: write `"Tested on x86_64-linux"` instead of bulleted tool logs (`nixpkgs-vet`, `ldd`, test counts).
  - No LLM framing or punctuation tells: no `"Requesting changes for two regressions..."` / `"Two issues with..."` openers, and no em-dashes (`—`).
- Never append AI disclosure footers (e.g. `Prepared with ...`, `Assisted-by: ...`) to PR/issue comments or reviews unless the organisation or repository skill requires it; disclose AI assistance on commits (`Assisted-by:`) and PR descriptions where the repo requires it.
- Show the real test results, most of the time: the PR body's validation and replies to review
  findings get a short summary of what ran, where, and the numbers, plus the proof run (the test
  fails on the old or a deliberately broken version). Use the independent reviewer's test data
  too, but don't mention the review or the second session: it doesn't matter to maintainers. One
  line each, numbers over adjectives, short and natural. Mesh-LLM
  #2673 ("the old code gave `[Recorded, Other, Unknown]`"), #2684 and #2670.
- Pasted outside text (another assistant's blueprint, a template from elsewhere) is input: check
  every claim against our real state and rewrite it in his voice.

## 5. Branches, pushing, opening

- Clone to `~/Develop/github.com/<owner>/<repo>` with jj colocated; remotes `origin` = upstream,
  `fork` = `kleinbem/<repo>`. One jj workspace per PR branch.
- **Rebase onto the project's base branch from the matrix above (defaulting to `main`, e.g. `dev` for `tauri-apps/tauri` and `quattro` for `omacom/omarchy`) right before every push and before opening**, even when the
  new commits look unrelated; rerun the affected checks and the pre-flight on the new head. Don't
  trade the rebase for a note in the PR. When main moves faster than a pre-flight (Mesh-LLM: every
  20-30 minutes), still rebase right before the push, but rerun the pre-flight only if the new
  commits touch code, tests or the CI catalog; after script- or doc-only commits the green run on
  the previous base stands (Martin's OK, 2026-10-29).
- An approved PR with green CI isn't pushed to for a non-blocking point: a push needs the CI
  approved again and can miss the merge window. Send the fix as a follow-up and say so in the
  thread (Mesh-LLM#2698's P3).
- Maintainers push to contributor branches: fetch the fork before every push and build on its
  head. Keep "Allow edits by maintainers" on.
- Push complete changes, not small steps: fork CI often needs maintainer approval per push, and
  some repos dismiss approvals on push. Once a review has started, follow the project's rule on
  force-pushing.
- Take commit SHAs from git or the API, never type or complete them.
- **Refresh the repository skill before opening a PR** (and before marking one ready, if the
  skill is older than a week): rerun its measurement commands and reread the repo's
  `CONTRIBUTING.md`, `AGENTS.md`, PR template and workflows for changes since the skill's date;
  fold new reviewer patterns and rule changes into the skill and merge that first
  (`contribution-skill-authoring`, section 6). A monthly routine refreshes all skills as well.

## 6. Independent review before ready

Before a PR goes ready (or, if it already is, before its first human review), a fresh session
reviews it on the default model: the fresh context makes it independent, not another model. The
author session is blind to its own choices. Reviews cost token budget, so run the layered quality
checks from section 3 (`rust-review`/linters, `mutants-semver` where applicable, and local
`revue diff`) first, then run one independent review before opening and rerun only after
substantial changes. For buzz this is also upstream's rule
(`AGENTS.md`: an agent review ran and its blockers were fixed or declined; buzz-app dropped that
checklist in block/buzz-app#4213).
- The author session writes a handoff from the template `review-handoff.md` next to this skill
  (`~/.agents/skills/upstream-contributing/review-handoff.md`) to
  `~/.cache/<repo>-<N>-review-handoff.md`, and gives Martin the prompt at its end. Martin starts
  the review session. `revue diff` and bot reviews (CodeRabbit) are mechanical pre-layers, never a
  substitute: do not propose marking a draft ready (or opening a non-draft PR) until the handoff
  exists and a fresh-session review has run (Mesh-LLM/mesh-llm#3298).
- When a point fix for an earlier review changes the mechanism (e.g. switching `append(true)` to
  `write(true) + seek`), re-audit the new mechanism across process, permission, and platform
  boundaries instead of treating the finding as closed.
- The reviewer only reads: no edit, commit, push or comment. It checks against the sources of
  truth in the checkout, the repository skill's "Review checklist", the PR body, and every fix
  from earlier rounds.
- Findings come back to the author session; Martin decides which to take. Rerun the review after
  substantial changes.
- For issues-only repos (berd) or where Martin writes the final text himself (e.g. Hyprland, quickshell), the
  review covers the code and any prepared drafts or notes.

## 7. Public steps need Martin's explicit OK

Opening a PR or issue, marking ready, commenting, force-pushing a reviewed PR, closing, posting
human reviews: each is a separate confirmation, even inside a "continue" plan, and especially when
new open points came up after the go-ahead. **PRs stay draft until Martin says ready.** Automated
`nixpkgs-review-gha` build-result tables on ready PRs are exempt (helpful CI evidence, not prose;
keep `post-result=false` on drafts). Some
project skills note stricter upstream defaults (e.g. hyprwm expects human-authored texts and
pushes); flag that to Martin and follow his explicit instruction.

## 8. After opening

- Answer every bot or AI review comment (Codex, CodeRabbit, maintainers' 🤖 agents): fix it, or
  reply in one line why not. Unanswered ones can get a PR closed.
  After every push, list each open PR's unresolved threads (`gh api graphql` reviewThreads,
  `isResolved`): a CodeRabbit thread on Mesh-LLM#2494 went unanswered for three days and turned an
  approval into "changes requested".
- After answering a human review, re-request it: the reviewer gets no other signal that it's their
  turn. `scripts/rerequest-candidates.sh` (next to this skill) lists open PRs whose reviewer
  commented or requested changes before your last push and isn't requested again, with the
  `gh api` call for each. Re-requesting notifies the reviewer, so it needs Martin's OK (section 7).
- A point the PR's own change causes is not out of scope: Mesh-LLM#2684 declined CodeRabbit's
  Windows-ACL point as a follow-up, and a maintainer requested changes for it, because the new
  rename had lost the DACL the old in-place write kept. Fix regressions in the PR; defer only
  what was already there.
- Track what you promise in a review ("I'll do a follow-up"): open it when the PR merges.
  Mesh-LLM#2528's promised follow-up was prepared but not opened after the merge.
- Don't ping maintainers. When a PR waits: check the project's usual merge times for outside PRs;
  file a legitimate bug report in an affected downstream project, linking the PR; only after about a
  day without movement, one short message in the official channel, sent by Martin.
- **Upstream first, in parallel:** our packages never wait for upstream. Carry the fix downstream
  (patch, `checkFlags` skip, `substituteInPlace`) with a comment linking the upstream PR or issue,
  and drop it in the update that ships the fix.
- **Pin every upstream issue or PR downstream immediately (mandatory):** whenever you create an
  upstream issue or PR, pin it in every affected downstream/repro/workaround repo in the same
  session — never leave it for later. Add `WORKAROUND(<project>): upstream: Owner/repo#N` on
  downstream workarounds (e.g. `kleinbem/nix-packages`), and record the link in the repro/test
  harness (e.g. `kleinbem/mesh-dev-plugin`'s `docs/CAPABILITY_AUDIT.md`, XFAIL `suites/*.toml`,
  or regression `tests/*.rs`). Always use `upstream: Owner/repo#N` or `tracking: Owner/repo#N`
  (never closing keywords before external links) so every workaround and XFAIL stays traceable
  and gets dropped once upstream ships the fix.
- Feed what reviewers taught back into the repository skill (one bullet with the PR number),
  what holds for the whole organization into the org skill, and cross-project lessons into this
  one: each fact at the highest layer where it is true.
