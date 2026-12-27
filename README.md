# skills

Agent skills from the kleinbem workspace, as a Claude Code plugin marketplace.

| Plugin | Skill | What it covers |
| --- | --- | --- |
| `upstream` | `upstream-contributing` | **Always loaded.** Router to the organization and repository skills, first-contact procedure, the workflow every upstream contribution shares, the switches table, the review-before-ready handoff template |
| `upstream` | `contribution-skill-authoring` | Writing and refreshing organization and repository skills (before the first contribution and before every PR) |
| `upstream` | `writing` | Shared rules for all `writing-*` skills: input-only boundary, human voice, anti-LLM style, link hygiene, and `Missing from input:` feedback |
| `upstream` | `writing-pr` | Pure input-to-output PR writer: takes facts or a draft PR and writes a concise, human-sounding PR title and body from that input alone |
| `upstream` | `writing-issue` | Pure input-to-output issue writer: takes bug/feature facts or a draft issue and writes a concise, human-sounding issue title and body from that input alone |
| `upstream` | `writing-comment` | Pure input-to-output PR/issue comment writer: takes facts or a draft comment and writes a short, human-sounding comment from that input alone |
| `upstream` | `writing-commit` | Pure input-to-output commit message writer: takes what changed, why, and format/trailer rules and writes a concise commit message from that input alone |
| `upstream` | `writing-review` | Pure input-to-output PR review writer: takes verdict and verified findings and writes a concise review summary and inline comments from that input alone |
| `nixos` | `nixos-org` | NixOS organization: the nixpkgs and nix AI policies, security, RFCs, repo table |
| `nixos` | `nixpkgs-contributing` | Nixpkgs contributions: base branch, commit and `meta` conventions, pre-push checks, review patterns |
| `nixos` | `nixpkgs-maintaining` | Nixpkgs maintainer work: update PRs, merge bot, teams |
| `nixos` | `nixpkgs-packaging` | Bringing an app into nixpkgs end to end: shape, workaround-free loop with upstream, tests, platforms and hardware, fleet use before merge, after merge |
| `nixos` | `nixos-hardware-contributing` | NixOS/nixos-hardware: Nixpkgs AI policy, CONTRIBUTING and template, nixfmt + run-tests CI, merge queue, the Pi owner's review style |
| `nixos` | `nixpkgs-reviewing` | Reviewing Nixpkgs pull requests: triage, mechanical verification, derivation and module auditing, and drafting concise GitHub suggestions with AI disclosure |
| `nixos` | `nix-contributing` | NixOS/nix: human-written texts only (agent prepares facts and code), bug reports on release and master, release notes, CI and merge queue, the Nix team's triage |
| `block` | `block-org` | Block organization (block/*): DCO and org checks, security, governance, repo table |
| `block` | `buzz-contributing` | Pull requests to block/buzz: title, DCO, PR template, tests and checks |
| `block` | `buzz-app-contributing` | Pull requests to block/buzz-app (Buzz 1.0): DCO, Co-authored-by, PR template, hooks and CI, reviewers |
| `block` | `berd-contributing` | Issues for block/berd (no outside PRs): the forms, building on NixOS, what the history shows |
| `block` | `catch-contributing` | block/catch (Berd's macOS sidecar): issue first, the bug template, building with nixpkgs' Swift |
| `ggml-org` | `ggml-org` | ggml-org organization: AI usage policies (Martin writes every text), where ggml changes go, repo table |
| `ggml-org` | `llama-cpp-contributing` | ggml-org/llama.cpp: issues before features, regression tests, module-prefixed titles, NixOS builds |
| `aaif-goose` | `aaif-goose-org` | aaif-goose organization (Agentic AI Foundation): governance, security, the move from Block |
| `aaif-goose` | `goose-contributing` | aaif-goose/goose: issues first, Ready before a PR, NixOS build without Hermit |
| `mesh-llm` | `mesh-llm-org` | Mesh-LLM organization: attribution, security, how the repos relate |
| `mesh-llm` | `mesh-llm-contributing` | Mesh-LLM/mesh-llm: builds, validation, commit and PR rules, pre-flight CI |
| `mesh-llm` | `skippy-contributing` | Mesh-LLM/skippy: Skippy runtime & CLI builds, offline tests, `PR checks` acceptance-criteria gate, fork CI |
| `mesh-llm` | `mesh-packaging-contributing` | Mesh-LLM/mesh-packaging: composition-only rules, package matrix, tests, commit and PR rules |
| `mesh-llm` | `mesh-llm-python-sdk-contributing` | Mesh-LLM/mesh-llm-python-sdk: checksum manifest, tests per Python version, commit and PR rules |
| `mesh-llm` | `capsules-plugin-contributing` | Mesh-LLM/capsules-plugin: DCO, fork CI, changelog, lock hygiene, commit and PR rules |
| `mesh-llm` | `openai-endpoint-plugin-contributing` | Mesh-LLM/openai-endpoint-plugin: SDK pin, fork CI, compatibility docs, commit and PR rules |
| `mesh-llm` | `blackboard-plugin-contributing` | Mesh-LLM/blackboard-plugin: SDK pin, `rmcp` alignment, CI, commit and PR rules |
| `mesh-llm` | `documents-plugin-contributing` | Mesh-LLM/documents-plugin: SDK pin, `--print-package-manifest`, release-only CI, commit and PR rules |
| `archlinux` | `archlinux-org` | Arch Linux: no AI policy (our rule instead), governance, channels, 0BSD package sources, repo table |
| `archlinux` | `aur-contributing` | The AUR: submission rules, PKGBUILD and Rust guidelines, split packages, clean-container builds in kleinbem/aur-packages |
| `noooste` | `noooste-org` | Noooste (personal account): security reports, repo table |
| `tao12345666333` | `tao12345666333-org` | tao12345666333 (personal account): security reports, repo table |
| `tao12345666333` | `amp-acp-contributing` | tao12345666333/amp-acp: AGENTS.md doc table, Bun CI, fake-CLI tests, racy steering test, nixpkgs angle |
| `brendonovich` | `brendonovich-org` | Brendonovich (personal account): security reports, repo table |
| `brendonovich` | `swift-rs-contributing` | Brendonovich/swift-rs: build.rs `swift build` args, macOS-only CI, burst merges, nixpkgs Swift-macros angle |
| `nlewo` | `nlewo-org` | nlewo (personal account): security reports, channels, repo table |
| `nlewo` | `comin-contributing` | nlewo/comin: maintainer's stance on signature code and go-git bumps, go test + flake check, vendorHash, merge-commit style |
| `noooste` | `garage-ui-contributing` | Noooste/garage-ui: Conventional Commits PR titles, coverage gate, maintainer's review style, nixpkgs angle |
| `tifyr` | `tifyr-org` | tifyr organization: security reports, repo table |
| `tifyr` | `gimp3-mcp-contributing` | tifyr/gimp3-mcp: CLAUDE.md as guide, ruff-only CI, CodeRabbit, GIMP-bound tests, mcp version cap |
| `sptapyo` | `sptapyo-org` | SPTApyo (personal account): security reports, repo table |
| `sptapyo` | `nix-app-center-contributing` | SPTApyo/nix-app-center: size guide, AI ownership rule, Conventional Commits, coverage gate, agent safety rules, testing on a config copy |
| `wimpysworld` | `wimpysworld-org` | Wimpy's World: security reports, Tailor rulesets, repo table |
| `wimpysworld` | `nothing-but-nix-contributing` | wimpysworld/nothing-but-nix: AI policy (no AI co-author, `Assisted-by:`), AGENTS.md as spec, lint script, dispatch-only tests |
| `anduril` | `anduril-org` | anduril organization: security reports, repo table |
| `anduril` | `jetpack-nixos-contributing` | anduril/jetpack-nixos: AGENTS.md (Simplified Technical English, devkits only), PR template, CI (eval plus checks), kernel config per L4T release |
| `omacom` | `omacom-org` | omacom organization (was basecamp): AI stance, bots, security reports, channels, repo table |
| `omacom` | `omarchy-contributing` | omacom/omarchy: bugs-only issues, omarchybot triage, duplicate PRs, PR template, tests |
| `omacom` | `omarchy-pkgs-contributing` | omacom/omarchy-pkgs: PKGBUILD guidelines, patch maintenance, Greptile AI review, verification |
| `omacom` | `hype-contributing` | omacom/hype: title style, CI, outside PRs, testing in the Nix sandbox |
| `hyprwm` | `hyprwm-org` | hyprwm organization: vouch gating, strict AI usage policy, CI, repo table |
| `hyprwm` | `aquamarine-contributing` | hyprwm/aquamarine: DRM/Wayland backend, dynamic CRTC masks, output reconnection on mode gain |
| `hyprwm` | `hyprland-contributing` | hyprwm/Hyprland: wl_output global removal grace period, monitor rule VRR on reload, EGL teardown |
| `hyprwm` | `hyprbars-contributing` | hyprwm/hyprland-plugins (hyprbars): inactive titlebar color, workspace scoping, app title resolution |
| `alsa-project` | `alsa-project-org` | alsa-project organization: audio architecture, DCO sign-off, repo table |
| `alsa-project` | `alsa-ucm-conf-contributing` | alsa-project/alsa-ucm-conf: UCM2 profiles, Snapdragon X Elite (x1e80100) configs, DMI matching |
| `outfoxxed` | `outfoxxed-org` | outfoxxed organization: Quickshell toolkit, channels, repo table |
| `outfoxxed` | `quickshell-contributing` | quickshell: QML URL interceptor, avoiding synchronous scanDir deadlocks, Qt 6.12 singletons |
| `charmbracelet` | `charmbracelet-org` | Charm organization: features via Discussions, Conventional Commits, meta CI, security, repo table |
| `charmbracelet` | `gum-contributing` | charmbracelet/gum: org issue forms, gum PR template, Go build on NixOS, slow outside-PR history, `gum table` CSV parsing |
| `netbirdio` | `netbirdio-org` | NetBird organization: discussion-first triage, CLA, no attribution trailers, security, repo table |
| `netbirdio` | `netbird-contributing` | netbirdio/netbird: Issue Triage form, high-risk areas, `[tag]` titles, PR template docs gate, NixOS build, outside-PR history |
| `tauri-apps` | `tauri-apps-org` | Tauri organization: AI tool policy (`ai-slop`), signed commits, covector change files, security, repo table |
| `tauri-apps` | `tauri-contributing` | tauri-apps/tauri: `dev` base, `.changes/*.md`, feature issues first, bundler reviewers, outside-PR history, GStreamer plugin download |
| `determinatesystems` | `determinatesystems-org` | Determinate Systems organization: no AI policy, CodeRabbit, security reports, channels, repo table |
| `determinatesystems` | `nix-src-contributing` | DeterminateSystems/nix-src (Determinate Nix): upstream AI policy dropped, `Assisted-by:` trailer, bug template, nix-src versus NixOS/nix, public binary cache, fork CI, outside-issue history |
| `kleinbem-fleet` | `kleinbem-fleet` | Orientation for the kleinbem NixOS + OpenWrt fleet workspace |
| `kleinbem-fleet` | `agent-ops` | Long-running work: watching builds and CI, polling without rate limits or YubiKey popups, waiting productively |
| `kleinbem-fleet` | `jj-workflow` | jj in the fleet: workspaces for concurrent agents, pushing, bookmarks, rebasing PRs with bot commits, signing |
| `kleinbem-fleet` | `fleet-retro` | Manual (`/fleet-retro`). Post-session or post-PR retrospective: route corrections and CodeRabbit catches into AGENTS.md, ADRs, glossary, skills, or checks |
| `kleinbem-fleet` | `arch-review` | Manual (`/arch-review`). Strategic architecture and domain-alignment review: glossary/ADRs, hotspot scan for deep modules, architecture symbol/Mermaid checks, boundary tests, merge-danger triage |
| `kleinbem-fleet` | `fleet-housekeeping` | Pre-PR 9-question short pass and weekly read-only full pass that scouts the whole repo and files bounded `housekeeping` issues (adapted from ArjanCodes/agent-baseline, MIT) |
| `kleinbem-fleet` | `unattended-work` | Scheduled issue-to-PR workflow: picks collaborator-authored issues via `pick-issue.sh`, builds in isolated `jj` workspaces, gates diffs via `classify-diff.sh`, and auto-merges or queues drafts |
| `kleinbem-fleet` | `fleet-release` | Manual (`/fleet-release`). Deterministic signed-tag release workflow (`prs`, `CHANGELOG.md` notes, `tag` with optional moving major tag, workflow/release verification, and `undo`) |
| `kleinbem-fleet` | `steward-findings` | Triaging and fixing CodeRabbit proactive review findings from `coderabbit-steward` via its Bearer API and rolling `cr-findings` issues |
| `kleinbem-fleet` | `brand-sync` | Coordinating Martin's public brand, 2026 CV, website/blog SSOT, API profile sync, and cross-platform launch copy |
| `kleinbem-fleet` | `web-audit` | Manual (`/web-audit`). Frontend UI token drift, headless Chromium WCAG AA contrast & visual checks, SEO/OG tags, Lighthouse/pa11y, broken links, and security headers (adapted from ArjanCodes/agent-baseline, MIT) |
| `kleinbem-fleet` | `email-triage` | Structured Gmail inbox triage (ArjanCodes Part 7): approved reversible auto-actions via `gmail` CLI, drafts with explicit `[GAP]` markers, and one numbered approval digest |
| `matepad-pro` | `matepad-pro` | Operations, diagnostics, headless APK management, and reverse tunnels for Huawei MatePad Pro |
| `rust` | `rust-best-practices` | Idiomatic, robust, maintainable Rust (ownership, API design, error handling, two-tier Clippy lints; adapted from morganlinton/BeautifulRust) |
| `rust` | `rust-review` | Prioritized Rust code review (soundness/UB, error handling, API design, idiom) with concrete fixes |
| `rust` | `rust-port` | Porting C, C++, Python, Go, or JS/TS to idiomatic Rust with matching behavior and ported tests |
| `python` | `python-best-practices` | Idiomatic, robust, maintainable Python (typing, data modeling, error handling, async concurrency, packaging, testing, and two-tier Ruff + pyright/mypy lints) |
| `python` | `python-review` | Prioritized Python code & PR review (correctness/security, cohesion/coupling/DI, typing, error handling, idiom) with concrete fixes |
| `typescript` | `typescript-best-practices` | Idiomatic, robust, maintainable TypeScript (strict typing, wire-contract verification, async/error handling, React & TanStack Query lifecycles, Vitest/Playwright, and two-tier ESLint/Biome + tsc configs) |

Contribution skills have three layers: `upstream-contributing` (always loaded) routes to the
organization skill (`<org>-org`) and the repository skill (`<repo>-contributing`). Those two are
manual skills (`disable-model-invocation: true`): out of every session's context, run with
`/<name>` or read by the agent as files. One plugin per GitHub organization.

A skill that only runs when someone asks for it (a retro, an architecture review) is manual
too. Keep model invocation only where the agent must load the skill on its own, including
skills a timer or routine loads by name (`steward-findings`): manual skills can't be loaded
with the Skill tool. Every model-invoked skill's description sits in each agent's context on
every turn, so CI caps it at 300 characters: what the skill does and when to load it.

nix-config links [mattpocock/skills](https://github.com/mattpocock/skills) into the same flat
skill directories under its own names, and fails the build on a duplicate. A fleet skill with a
generic name therefore gets a prefix (`fleet-retro`), never the upstream one.

## Install in Claude Code

```
/plugin marketplace add kleinbem/skills
/plugin install upstream@kleinbem
/plugin install nixos@kleinbem
```

Plugins carry no `version`, so an update picks up the latest commit.

## Other agents

Each skill is a plain `SKILL.md` under `plugins/<plugin>/skills/<skill>/`. The kleinbem
fleet links them into every agent's skills directory (Claude Code, opencode, Gemini,
Codex) with home-manager; see `nix-config/modules/home-manager/ai-agents.nix`.

## Layout

```
.claude-plugin/marketplace.json
plugins/<plugin>/.claude-plugin/plugin.json
plugins/<plugin>/skills/<skill>/SKILL.md
```

Check changes with `just check` (`scripts/check-skills.py` and `claude plugin validate .`), the
same checks CI runs on every PR.

## Monthly refresh

`prompts/refresh-skills.md` is the refresh job for the organization and repository skills.
`just refresh-skills [scope]` runs it with a local agent in a throwaway clone that is deleted afterwards
(`AGENT=claude`, the default, or `AGENT=goose`). The agent gets only a fine-grained token for
this repo (contents and pull requests write), read from `/run/secrets/skills_refresh_token`
(nix-config sops) or `SKILLS_REFRESH_TOKEN_FILE`; without it the run stops. It opens at most one PR, which merges by itself once CI is green. Until it runs on our own stack (#30), a Claude Code cloud routine runs the same prompt on
the 1st of each month.
