---
name: buzz-app-contributing
description: Use when preparing, updating, or reviewing a pull request or issue for block/buzz-app (Buzz 1.0, the new Tauri + React desktop/web client) to follow its AGENTS.md engineering standard, DCO and Co-authored-by rules, CONTRIBUTING.md ready steps, hooks and CI, and to know who reviews and how outside PRs fare.
disable-model-invocation: true
---

# block/buzz-app Contribution & PR Workflow

Summary as of 2026-12-01 (main `380120f`); current PR status in section 9.

Layer 3 of 3: read `upstream-contributing` and `block-org` first (as files, `~/.agents/skills/<name>/SKILL.md`).
This skill holds only what is specific to block/buzz-app and wins where they differ.

Sources of truth: `AGENTS.md` (root, the rules for agents), `CONTRIBUTING.md` (root: setup,
running, layout, making a change, testing, review), `src/shared/design-system/DESIGN.md` (UI
work), `CODEOWNERS`, `.github/workflows/`, the `main` rulesets. #4213 (2026-11-22) replaced the
1,000-line `docs/contributing.md` with that short `CONTRIBUTING.md`, cut `AGENTS.md` from about
450 lines to about 100 and deleted the design-system `AGENTS.md`: rules this skill cited from them
before are gone unless restated below. There is **no** PR template, and `GOVERNANCE.md` only
links Block's org governance. Read them before acting on a rule from memory; they change daily.

Shape: Buzz 1.0 (`v1.0.10` on 2026-11-30; Buzz 0.X stays in `block/buzz`). Created 2026-09-10;
over 4,170 PRs and issues in ten weeks, a dozen Block engineers merging many PRs a day, most PRs
written and reviewed by agents. The app and Cargo package are named `Buzz` (#789), identifier
`xyz.block.buzz.desktop` (#1656). It is a client of `block/buzz`'s relay; Shared compute embeds
`Mesh-LLM/mesh-llm` (`src/bundled/mesh-compute/compute/`). Not the same repo as `block/buzz`:
different files, rules, toolchain and reviewers.

## 0. Hard rules that decide the agent's role
- **Outside PRs are accepted** (no close-external-prs gate), but outside merges are rare (section 7).
  The realistic contribution is a small, well-evidenced fix, or a precise issue.
- **AI use is expected.** `AGENTS.md` addresses agents directly. Agent attribution is a
  **`Co-authored-by` trailer**, not "none needed" as in block/buzz:
  > An agent committing as its human adds a `Co-authored-by` trailer for itself, and an agent
  > committing as itself credits its human.

  So a commit that goes out as Martin carries `Co-authored-by: <agent> <noreply address>` for the
  agent that wrote it (per change, as always).
- **DCO sign-off on every commit** (`git commit --signoff`; "The DCO check fails without it",
  `CONTRIBUTING.md`). `DCO Check` is a required status check. Only after Martin reviewed the change.
- **`FOUNDATION` files** (source comment `FOUNDATION: <responsibility>`, 16 of them): the
  "explicit human guidance before editing" rule left `AGENTS.md` in #4213, but the markers
  remain. From outside: still don't touch them in a PR without a maintainer's agreement.
- **Open-source boundary** (`AGENTS.md`, "Open source"): "every feature must work for any
  community or distributor". Nothing that only makes sense for one organization (internal hosts
  such as `*.communities.block.xyz`, private orgs, tickets, links) in code, tests, docs, and "the
  same goes for issues, PR text, commit messages and reviews". Company-specific behaviour goes in
  a private plugin; a host change made for one must be a general extension point. Distributor
  values use `BUZZ_*` build-time env vars (`docs/configuration.md`).
- **Human testing is Martin's** (section 5). Never claim it for him. Agents reproduce or record
  UI behaviour with the headless browser fixture in `tests/browser/` (video on) and "don't launch
  native desktop builds unless the human asks"; never `just desktop me` (the owner's account).
- Texts: agent drafts, Martin reviews (repo has no rule against agent-written texts).
  Observed convention: comments an agent writes through a human account start with `🤖`
  (e.g. "🤖 Fixed in <sha>: …", #1325, #1498). Martin decides whether his replies follow it.

## 1. Before starting
- Search PRs and issues; many internal PRs are open at any time (183 open on 2026-10-28), and
  the area may already be in flight on a staff branch. Don't compete with an open PR.
- No issue-first rule. Issues are barely used (19 ever; outside issues #1037, #1090, #1569,
  #1600, #1613 have no reply); `CONTRIBUTING.md` sends bugs to GitHub issues. For anything beyond
  a small fix, state outcome and non-goals in the PR; expect a maintainer to rescope or take it over.
- "Keep each PR to one change" (`CONTRIBUTING.md`); "Every PR must leave a functioning main ...
  make PRs the smallest complete change that solves the task" (`AGENTS.md`). The written scope
  checkpoint and 9/10 bar were removed in #4213; reviewer agents scored against them before.
- **Plugins & relay scale** (`AGENTS.md`): new public features that fit the plugin API go to
  `block/buzz-plugins` first (bundling a new plugin needs core-maintainer agreement each time);
  default-off changes follow `docs/plugin-defaults.md`. "Every client reconnects at once after a
  relay restart, so design relay paths for the whole fleet": reconnect from a cursor (#2308),
  jitter + capped backoff, event-driven refresh with a long backstop over short polls (#2215).
- UI changes: read `src/shared/design-system/DESIGN.md` (about 180 lines since #4213: which
  component fits which job, the rules the design checks enforce) first. Shared components, tokens
  and Tabler icons from `src/shared/design-system/icons`; "don't restyle shared controls locally".
  Panels opened from conversations: its "Inline panel sheets" section (#4556).
- Hosts: "Product logic lives once in `src/features/`. The desktop and browser hosts own only I/O
  and secrets."
- Significant product changes update `docs/buzz-help.md` ("Agents answer product questions from
  it, so keep it short"). Tools in `src/buzz-mcp/` are the reference interface for every Buzz
  agent: many small tools with real schemas, not one tool with an action argument (#1937).

## 2. Commits and title
- **Squash-only** (ruleset), so the PR title is the commit subject. No title validation.
  Conventional Commits are common but not required (674 of 1,154 merged titles); plain
  imperative sentences are equally normal ("Let plugin pages declare their own icon"). Use
  `type(scope): …` to stay consistent with block-org.
- Every commit: `Signed-off-by: Martin Kleinberger <email>` plus the agent's `Co-authored-by:`.
  Keep both when rewriting.
- Force-push: no written rule since #4213 (it had "never rewrite others' commits" and
  `--force-with-lease`; keep both). No "no force-push during review" rule (unlike block/buzz), but
  reviewers review exact heads (they cite SHAs), so push complete revisions.

## 3. What a mergeable PR contains
- **Tests** (`AGENTS.md`, "Tests", rewritten in #4213): keep a test only if it survives a clean
  rewrite and its failure means a real break (wire formats, saved data, permissions, data loss,
  something a user sees). Don't test how the UI looks, which internals ran, source text, or
  mocks; when fixing a bug, extend an existing test before adding one.
- **Cheapest layer that can see the failure**: Vitest next to the code, React Testing Library for
  components, no hook mocks; a browser journey (`tests/browser/`, CI runs Chromium and WebKit)
  only for what needs a real browser. "Never hide a flake with retries, longer timeouts or looser
  assertions"; browser tests import `test` from `tests/browser/playwright-test.mjs`.
- **Fail-then-pass evidence**: reviewers and authors state that the test fails on the old code
  (#844, #1325).
- **Description** (no template): the merged PRs use free headings (`## Summary`/`## Details`,
  `## Why`/`## What`/`## Testing`, …). Include: problem with a reproduction on `main` (commit),
  fix, outcome and non-goals, exact validation with host and mode (see section 4), deferred
  checks; screenshots for visual changes, "and bigger behavioral changes a video"
  (`CONTRIBUTING.md`). #1247 is a good outside example.
- UI: checked in both themes, narrow and wide, enlarged text, keyboard and pointer.

## 4. Pre-push gate
`AGENTS.md`: "Run focused tests for what you changed. The git hooks own formatting, lint, type
checks and related tests, and CI runs everything." No full suite locally unless asked.
- Pre-commit hook: staged-name check, icon policy, Biome (`--error-on-warnings`), rustfmt.
- Pre-push hook: `tsc --noEmit` + related Vitest tests, `design:typecheck` + `design:check`,
  `cargo clippy --workspace --locked --all-targets -- -D warnings` (for Rust changes).
- **jj doesn't run git hooks.** Run them by hand before pushing: `bin/lefthook run pre-commit
  --all-files` and the push checks (`bin/pnpm exec tsc --noEmit`, `bin/pnpm exec vitest related
  <changed-files> --run` — or full `bin/pnpm exec vitest run` when `package.json` changes or a
  source file is deleted — plus `bin/pnpm exec vitest run src/app/pages.integration.test.mjs`
  for changes under `src/` and `bin/pnpm exec vitest run src/shared/theme/tokens.test.ts` for
  changes to `src/shared/styles/tokens.css`, matching `scripts/check-push.mjs`,
  `bin/pnpm design:typecheck && bin/pnpm design:check`, `bin/cargo fmt --all -- --check`,
  the clippy line above). Hermit runs on the fleet's NixOS (nix-ld), so the `bin/` commands
  work as written.
- jj: `jj squash` into a described commit opens an editor; pass `--use-destination-message`.
- Manual testing: `BUZZ_DEV_VIEWER= just desktop` runs a separate development identity
  (`CONTRIBUTING.md`); report host and mode exercised.
- Work from a freshly fetched `main` (`AGENTS.md`, "Worktrees"; never `git stash`).

NixOS notes (as of 2026-11-01):
- Hermit pins just 1.58.0, Node 24.22.3 (#3589), pnpm 11.8.0, CMake; Rust 1.98.1 now comes from
  `rust-toolchain.toml` through Hermit's `rustup` (#1871), stock Lefthook 2.2.2
  (the patched `2.2.3-buzz.1` is gone since #1644). **Use Hermit:** it runs here since nix-ld
  (verified 2026-11-09: `bin/cargo` 1.98.1, `bin/lefthook` 2.2.2, which satisfies `min_version`).
  The nixpkgs notes below are the fallback.
- Verified fallback (non-interactive one-shot command): `nix shell nixpkgs#nodejs_24 nixpkgs#pnpm_11
  -c bash -lc 'pnpm install --frozen-lockfile --ignore-scripts && node --test tests/integration/<file> && pnpm exec biome check --error-on-warnings <files>'`.
- Verified: `nix shell nixpkgs#cargo nixpkgs#rustfmt -c cargo fmt --all -- --check`.
- Rust desktop tests: run through the nixpkgs `buzz-app` package build (nixpkgs-review-gha
  runs), not locally.
- nixpkgs has rustc 1.99, pnpm_11 11.27, lefthook 2.1.15. nixpkgs' lefthook is still below
  `min_version` (2.2.2) and is rejected, so run the hook commands directly. Newer clippy may flag
  existing code: compare with `main`.
- Desktop (Tauri) needs WebKitGTK/GTK, libsecret, dbus (native notification tests), ffmpeg ≥ 8
  for media tests; borrow from a Nix build env of a Tauri package. Playwright browsers:
  nixpkgs' `playwright-driver.browsers` must match `@playwright/test` 1.63.0.
- Heavy suites belong on GitHub runners: the fork's own CI (`ci.yml` runs on `pull_request` and
  `workflow_dispatch`) or a pre-flight repo, not the workstation.

## 5. Ready for review
`CONTRIBUTING.md`, "Get it reviewed": open as **draft**; "Try the change in the app yourself
before you ask for review. When CI is green and you're happy with it, mark the PR ready." The
four-step checklist and the `buzz-review-completed` marker were removed in #4213 (2026-11-22);
our own review before ready (`upstream-contributing`, section 6) still runs.

Never attest a test the human didn't run. When Martin can't run a change himself (macOS-only
code, no Mac), say so in Testing: "I have no Mac; the test ran on GitHub's macOS runner (link).
On macOS: `<command>`" (#1780). Make his test easy: one script that shows each test failing on
`main` and passing with the PR, and for a packaging or tooling change the real use too (#1781:
the Nix-built goose-acp staged without network, answering an ACP `initialize`); pre-run it first
so his run has no surprises.

Marking ready also triggers the Codex review (section 6).

## 6. CI, bots and reviewers
- Required to merge (`main` ruleset): `CI required` (aggregate of JS ×3, Rust and tool
  integration, browser measurements, browser-journey shards, native fixture), `DCO Check`,
  **1 approving review from a code owner** (`@block/buzz-oss-team`; Builderlab plugin also
  `@block/buzz-builderlab-oss-team`). `require_extra_approval_for_unattributed_changes` is set
  (meaning unverified). Stale approvals are not dismissed on push. Checked 2026-11-21; not
  rechecked 2026-12-01 (API blocked); `CI required` is still the aggregate job in `ci.yml`.
  `mesh-cross-node.yml` runs `cargo test --locked -p buzz-mesh-compute` plus
  `scripts/ci-mesh-cross-node.sh` when Shared compute paths change.
- Fork PRs: only `DCO Check`, `Semgrep OSS`, `zizmor` run at first; `CI` sits in
  `action_required` until a maintainer approves the run (#1556, #1571, #1576).
  Normal, not a failure. An approval alone doesn't unblock it (#1556, #881). Windows validation is
  manual dispatch only; Linux CI is not Windows evidence (#1247 fixed tests that failed there).
  `main` fails that Windows job (9 findings on 2026-11-09), so check a change with `clippy-diff.yml`
  in `kleinbem/mesh-llm-ci`:
  `-f repo=kleinbem/buzz-app -f platform=windows -f toolchain=repo
  -f packages='Buzz buzz-agent-controller buzz-credential-store buzz-mesh-compute'` plus the
  merge base and head SHAs, adding any changed crate the list doesn't reach; it fails only on
  findings the change adds (#1778, #1779, #1780, #1961: 0 new each).
- Advisory flake check reruns changed tests 10× per engine; a flaky new test shows up there.
- **Reviewers are mostly agents** run through maintainers' accounts:
  `chatgpt-codex-connector[bot]` (on open, ready, or `@codex review`; P1–P3 badges; reviews
  outside PRs too), wesbillman's "Star Lord" (Rocket/Mantis/Groot lanes, 9/10 score, cites
  reviewed head and base) and "Carl", kalvinnchau's, salman1993's and morgmart's agents
  (`🤖 [P2] …`), plus direct human comments (loganj, wesbillman). They comment, rarely
  Request Changes; "recommend blocking" / unresolved P1/P2 is a blocker either way.
  Approvers on the last 100 merged (2026-11-21): baxen 24, kalvinnchau 23, wesbillman 18,
  gilgtm 16, jedwards27 12, dr0uleau 4, kazemek21 3, joahg 3. Triage/merge of outside PRs seen
  from wesbillman, ngthuydiem (#1247), loganj (#1528).
- Recurring findings (sample of 60 merged PRs, 2026-10-23):
  - **Async/lifecycle ordering**: stale results after cancel/replace, state lost across
    remount or tab close, deferred visibility (#1527, #1521, #1325, #844, #1556).
  - **Bounded work**: unbounded accumulation or polling of terminal states (#1395, #1325).
  - **Necessity/scope**: unexplained incidental edits ("why change 60 to 40 in this PR? … move
    it to a separate PR", #1481); dead code after the change (#1475, #1405).
  - **Tests that can fail**: fixtures too uniform to catch the bug (#1481), coverage gaps proven
    by mutation (#1498).
  - **Accessibility**: accessible names, focus on disabled controls, contrast, `lang` (#1506,
    #1556, #1479, #35).
  - **Stale base**: conflicting heads are "not ready to merge into current main" (#35).
- Answer every finding in its thread: "Fixed in `<sha>`: <what>; <test> fails before, passes
  after" (#1556, #1527), or one line why not.

## 7. What the history shows (2026-11-21)
- Over 4,170 PRs and issues since 2026-09-10; fork merges remain almost entirely Block/Square/Cash
  staff (e.g. `joahg` #4055–#4118, `LordMelkor` #4014). Non-staff fork merges stay rare (#93, #1247,
  #1528). Internal PRs: median 11 h, p90 71 h to merge. GitHub's `CONTRIBUTOR` label means nothing
  here (staff keep membership private).
- Closures without merge are mostly self-closures (retargeted, cherry-picked into a bigger PR:
  #946 into #941 with authorship kept, #1063).
- Releases: Buzz 1.0 ships stable GitHub Releases (`release.yml`, `desktop-stable.yml`,
  `desktop-stable-feed.yml`) on annotated `vX.Y.Z` tags (`v1.0.6` on 2026-11-20, `v1.0.10` on
  2026-11-30), and
  pre-releases on `vX.Y.Z-preview.N` tags (`v1.0.7-preview.2`). Earlier beta `desktop-v*` tags are
  superseded.

Measurement commands (rerun on refresh):
```bash
gh api --paginate 'repos/block/buzz-app/pulls?state=all&per_page=100' --jq '.[] | {number, user: .user.login, assoc: .author_association, created: .created_at, merged: .merged_at, state, fork: (.head.repo.full_name != "block/buzz-app")}' | jq -s . > pulls.json
jq -r '.[]|select(.merged and .fork)|"\(.number) \(.user) \((((.merged|fromdate)-(.created|fromdate))/3600)|floor)h"' pulls.json
gh api repos/block/buzz-app/rules/branches/main
gh pr list -R block/buzz-app --state merged --limit 100 --json reviews --jq '[.[]|.reviews[]|select(.state=="APPROVED")|.author.login]|group_by(.)|map("\(.[0])=\(length)")|join(" ")'
```

## 8. After opening
- Expect silence until a maintainer approves CI; don't ping. If nothing moves for a week or
  two, one short message in the Buzz community (`README.md`, "Join a community"), sent by Martin.
  The bug template's Discord link is Block's dead invite.
- Keep the PR rebased on `main`; reviewers check integration with current main.
- Issues: `.github/ISSUE_TEMPLATE/bug-report.md` (Block boilerplate, title `[Bug] …`; fill
  reproduce/expected/environment). Martin files them in the browser.

## 9. Our setup and current threads
- Fork `kleinbem/buzz-app` (remote `fork`, Actions disabled; run pre-flights via
  `kleinbem/mesh-llm-ci` `run.yml` with `repo=kleinbem/buzz-app`, `toolchain=1.98.1`); clone
  `~/Develop/github.com/block/buzz-app` (jj colocated), workspaces in
  `~/Develop/github.com/block/buzz-app.ws/`.
- Open PRs: ready (#1778 wipe refusal per profile, #1779 test tools on `PATH`, #1780 macOS git
  shim fixture, #1781 `BUZZ_GOOSE_ACP_BINARY`, #1961 temp dir parents, #2089 desktop menu category);
  drafts (#2376 `BUZZ_CLI_BINARY`, #2417 `SSH_AUTH_SOCK` without `/usr/bin/printenv`), plus
  `mesh-llm-0.80` and `cli-link-test-profile` prepared 2026-11-21. None merged as of 2026-12-01
  (`git log`; review state not rechecked). The Linux `buzz://`
  self-registration and `~/.local/bin/buzz` (#3386) patches stay Nix-only.
- Packaging facts: [references/packaging.md](references/packaging.md).
- Downstream: NixOS/nixpkgs#577918 (`buzz-app: init at 1.0.6`, tracking `vX.Y.Z` release tags;
  Shared compute uses `skippy-native-runtime` 0.80 from merged NixOS/nixpkgs#571722; bundled
  `goose-acp` wraps `goose-cli`; bundled `buzz` uses `buzz-cli`; relay in NixOS/nixpkgs#574877).

## Review checklist
For the review before ready (`upstream-contributing`, section 6):
- Run the review on the change rebased on freshly fetched `main`; one change per PR, smallest
  complete one (section 1).
- Open-source boundary: no Block-internal hosts, orgs, tickets, links or private chat references
  in code, tests, docs, commits or PR text (section 0).
- Tests per `AGENTS.md` "Tests": real contracts only, cheapest layer, no flake hiding,
  existing test extended first, fail-then-pass evidence (section 3).
- The pre-push gate ran by hand, since jj skips Lefthook (section 4), with host and mode stated.
- UI: both themes, narrow and wide, enlarged text, keyboard and pointer, screenshots.
- Commits: DCO sign-off only after Martin's review, `Co-authored-by:` for the agent (section 0).
- Body: problem with a reproduction on `main`, non-goals, exact validation; ready only after
  Martin tried it himself (section 5).
