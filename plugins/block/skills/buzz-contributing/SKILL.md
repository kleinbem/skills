---
name: buzz-contributing
description: Use when preparing, updating, or reviewing a pull request to block/buzz (Buzz relay, `buzz` CLI, shared crates, NIP specs) to follow its title, DCO, PR template, testing, and code-style rules and to run the checks before pushing.
disable-model-invocation: true
---

# block/buzz Contribution & PR Workflow

Layer 3 of 3: read `upstream-contributing` and `block-org` first (as files, `~/.agents/skills/<name>/SKILL.md`).
This skill holds only what is specific to block/buzz and wins where they differ.

Source of truth: `CONTRIBUTING.md`, `AGENTS.md` and `.github/PULL_REQUEST_TEMPLATE.md` in the
repo, summarised here as of 2027-01-01. Read them before acting on a rule from memory; they change. `AGENTS.md` holds the product
contract, the ready-for-review checklist and upstream's own "Review-Proven Rules".

**The repo shrank in 2026-12** to the relay and the web pages it serves, the NIP specs, shared
crates and the `buzz` CLI. The desktop app (#9563), the mobile app (#9901) and `buzz-acp`,
`buzz-agent` and `buzz-dev-mcp` (#10347) are gone, and open PRs against them were closed (#9778,
#10166, #10136). Desktop and agent-harness work goes to block/buzz-app (`buzz-app-contributing`),
mobile work to block/buzz-mobile (no skill yet; its bugs are filed in block/buzz).

## 0. Before writing code
- Search open PRs and issues for duplicates. The PR must link the closest one, or say "none found".
- Anything beyond a small fix: open an issue first and get the approach acknowledged.
  Large refactors, dependency swaps and style-only churn without one are usually closed.
- One logical change per PR. A bug fix plus a refactor is two PRs.
- Non-trivial changes: read `VISION.md`, the `VISION_*.md` docs for the affected surface and
  `TESTING.md` (plus any package-local one) first; the design must not work against them
  (`AGENTS.md`, "Product Contract").
- Changes to `migrations/`, `schema/` or schema-dependent `buzz-db` queries: read
  `docs/database.md` first. No new triggers, functions or foreign keys, no data backfills in
  migrations, never refuse a populated table, update every schema location, and stay compatible
  with the deployed relay (#8273). New migrations get a UTC timestamp name from
  `just new-migration <name>`; sequential numbers are frozen (#10284). `just migration-lint`
  (#10176) fails on a trigger, function, rule, foreign key, row write, missing `lock_timeout` or
  bad name; `just scope-lint-check` on a tenant statement without `community_id` (#10194). Run
  `./bin/pgschema apply` from the repo root, or a re-apply drops runtime partitions (#8487).
  `migrations/`, `schema/`, `crates/buzz-relay/` and `crates/buzz-db/` need approval from the
  relay owners' team `@block/buzz-beekeepers` in `CODEOWNERS` (#9708, #10204, #10680).
- Changes to how media is uploaded, resized, served or loaded: read `docs/media-handling.md` and
  update it in the same change (`AGENTS.md`, #10393).
- Apply `AGENTS.md`'s **Review-Proven Rules** before writing code; upstream mined them from its
  own review threads, and authors fix 70–100% of these findings once flagged:
  1. every caught failure leaves a durable retry record or propagates (no catch-log-succeed);
  2. fence async results by generation, clear derived metadata on every removal path;
  3. regression tests bind the production seam and are falsifiable (`TESTING.md`);
  4. bound every resource, loop and process tree;
  5. one user action = one atomic persist;
  6. a guard must not hide the only recovery affordance;
  7. new UI: audit assistive semantics (one owner per label, no duplicate screen-reader stops);
  8. every input modality (keyboard, pointer, hotkey) is a first-class seam;
  9. design every client-driven path (connect, reconnect, renewal, poll, catch-up) for the
     whole fleet running it at once: count relay reads per client and reconnect from a cursor,
     jitter and back off with a cap, prefer event-driven refresh over short polls, and on the
     relay assume every connect/auth cache misses (from relay load tests, #8846, #9012).
- **Open-source boundary** (`AGENTS.md`, since #9114): nothing that only makes sense inside
  Block (its communities and hosts, private repos, internal hosts, accounts, tickets, people).
  A feature must be generic; distributor-specific values go into release or deployment
  configuration through generic settings. Review judges purpose, not only strings. The one
  exception: `buzz://` links made only of opaque IDs may be cited (#10573).
- Every NIP spec lives here in `docs/nips/`, its formal models in `docs/formal/nip-<name>/`, also
  for what only the apps use (#10481). Protocol changes start here; the apps follow.
- Architecture conventions (`AGENTS.md`, "Key Patterns"): prefer a new Nostr event kind
  (`buzz-core/src/kind.rs`, handler in `buzz-relay`) over a new HTTP endpoint; channels scope by
  `h` tag; agent-facing operations go into `buzz-cli` first.

## 1. Commits and title
- Squash-merged: the PR title becomes the commit subject. Conventional Commits, type required
  (`feat`, `fix`, `docs`, `refactor`, `test`, `chore`), scope encouraged: `fix(relay): …`.
- Every commit needs a DCO sign-off (`Signed-off-by: Name <email>`, `git commit -s`); the DCO
  Check blocks the PR without it. `git rebase` and `git cherry-pick` need `--signoff` too. With jj, put the trailer in the description; when rewriting a pushed PR, keep it.
  The sign-off certifies the human owner wrote the change: only add it once they have reviewed it.
- AI-assisted PRs are welcome and need no disclosure, but the human owns and must have reviewed
  the final code. Clearly unreviewed submissions get closed.

## 2. What a mergeable PR contains
- **Tests:** new behaviour has tests; a bug fix has a regression test that fails without the fix.
  Prove it by running the test on `main` (fails) and on the branch (passes). If a test is
  impractical, say why in the description.
- **Docs:** new config variables documented. Relay settings are defined in
  `crates/buzz-relay/src/settings/mod.rs`; regenerate `docs/relay-settings.md` with
  `just relay-settings-doc`, a unit test compares them (#10351). New event kinds and HTTP
  endpoints per the CONTRIBUTING how-tos.
- **UI changes** (web): before/after screenshots or a short recording.
- **Description** follows the template: `## Summary`, `### Related issue` (link or "none found"),
  `### Testing` (exactly what was run). Also the key decisions/trade-offs and any deferred
  follow-up. When an upgrade needs operator action, add an **Upgrade notes** section before
  asking for review: who is affected, what to do and when, how to verify (#10441).

## 3. Code style
- `cargo fmt --all` (default rustfmt). `cargo clippy --all-targets --all-features -- -D warnings`.
- `#![deny(unsafe_code)]` everywhere; `thiserror` for libraries, `anyhow` in binaries;
  no `unwrap()`/`expect()` outside tests; `tracing` with structured fields.
- `clippy.toml` bans raw calls review kept catching (default `reqwest` clients,
  `redis::Client::open`, unbounded channels, `std::thread::sleep`, `todo!`); each error names the
  replacement. An exception is `#[expect(clippy::disallowed_methods, reason = "...")]`, never
  `#[allow]`; a new file under `tests/` starts with the `#![allow(...)]` line of its neighbours
  (#10077).

## 4. Pre-push gate
1. `cargo fmt -p <crate> -- --check` for every touched crate. Run it on the crate, not on single
   files: standalone `rustfmt` fails on files with `mod …;` and reports false alarms.
2. `cargo clippy -p <crate> --all-targets --no-deps -- -D warnings`. The repo pins Rust in
   `rust-toolchain.toml` (1.98.1 as of 2027-01-01, #8598); a newer clippy flags existing code. Before
   blaming the change, check whether the warning is in files the PR touches, and say so in the PR.
3. The touched crates' tests, including the regression test (see 2).
4. `just ci` (`check`, `test-unit`, `web-build`) is the full gate ("PRs that fail `just ci` will
   not be merged"). If it can't run locally, state precisely which parts did run.

Environment notes (NixOS):
- Hermit runs here (nix-ld): `. ./bin/activate-hermit`, or call `bin/cargo` (1.98.1), `bin/just`
  (1.46.0), `bin/node`, `bin/pnpm`, `bin/lefthook` (2.1.3) directly (verified 2026-11-09).
  Fallback: `nix shell nixpkgs#cargo nixpkgs#rustc nixpkgs#gcc nixpkgs#rustfmt nixpkgs#clippy`.
- `bin/cargo` is Hermit's rustup; the toolchain lives in `~/.rustup`. A toolchain installed by
  nixpkgs' rustup instead links through that rustup's store path, and every link fails
  (`ld-wrapper.sh: No such file or directory`, ld exit 127) once Nix collects it. Reinstall with
  Hermit's: `bin/rustup toolchain uninstall 1.98.1-x86_64-unknown-linux-gnu`, then any
  `bin/cargo` call installs it again (2026-11-15).
- The fleet hosts run envfs (nix-config `core.nix`), which serves `/bin/<tool>` from `PATH`. A
  hardcoded `/bin/kill` or `/usr/bin/env` therefore works here, but fails on stock NixOS and in
  the Nix build sandbox. Reproduce such a bug in the sandbox (the nixpkgs build), not with
  `bin/cargo test` on this host (#9530).
- jj doesn't run git hooks, and lefthook's pre-commit lanes act on staged files, which jj never
  stages: `bin/lefthook run pre-commit` checks nothing. Run the recipes those lanes run for the
  paths the change touches (Rust: `just fmt-check`, `just test-unit`, plus CI's `just clippy`;
  migrations and `schema/`: `just migration-lint`; `just file-size-check` always), and the DCO
  check by hand.
- Gates that build a lot go to a GitHub runner, not the PC. Proven script (buzz#8071,
  2026-11-09: fmt-check 5 s, clippy 332 s, file-size-check 4 s, test-unit 25 min) in
  `~/.cache/buzz-gates-runner.sh`. The runner inherits nothing from your shell, so the script
  starts with the merge base written in, in full (`git fetch` needs the whole SHA:
  `jj log --no-graph -r 'heads(::main@<remote> & ::<head>)' -T 'commit_id ++ "\n"'` with the
  remote that points at block/buzz: `upstream` in Martin's buzz checkout, where `origin` is the
  fork, unlike the usual convention; not the PR's base SHA, which differs once main moves):
  ```bash
  BASE=<merge-base SHA>
  . ./bin/activate-hermit
  rustup component add rustfmt clippy   # the runner's toolchain is minimal
  git fetch --no-tags --depth=1 origin "$BASE"
  export CHECK_FILE_SIZES_BASE=$BASE    # a shallow checkout has no merge base
  just fmt-check && just clippy && just file-size-check && just test-unit
  ```
  Dispatch: `gh workflow run run.yml -R kleinbem/mesh-llm-ci -f repo=kleinbem/buzz
  -f ref=<head SHA> -f platform=linux -f toolchain=1.98.1 -f script="$(cat <script>)"`.
  The rest of `just ci` is `sqlx-boundary-check`, `migration-lint`, `scope-lint-check`,
  `security-review-check`, `web-check` and `web-build` (the web ones need pnpm dependencies): add
  the ones the change touches, and say in the PR which parts ran.

## 5. Ready for review
`AGENTS.md`: open work as a **draft** and mark it ready only when, scaled to the change:
1. an agent review ran and its blockers were fixed or explicitly declined by the human;
2. an agent exercised the changed behaviour (a local relay with the changed events or endpoints,
   or the changed command);
3. **the human tested it themselves**. The agent gives exact steps and what working looks like,
   then waits for explicit confirmation; never mark this step done for them;
4. then `buzz-review-completed` goes into the PR description. Automated reviewers may skip a PR
   because of it, so it is an attestation: remove it (and go back to draft) if later edits
   change behaviour.

## 6. What the reviewers check
Most reviews are automated agents run by the maintainers: `chatgpt-codex-connector`, "Jude's
code review agent" (jedwards27), "Carl"/"Star Lord" (wesbillman), and the 🤖 reviews of
kalvinnchau, wpfleger96, ravarora2 and nathan-thillairajah.
They review the exact head commit, rate findings P0–P3, block on P1/P2, and re-review after
every push. Per `AGENTS.md` they post findings as comments, never as Request Changes, so a
comment saying "Blocking" or "recommend blocking" is a blocker without a formal review state.
Only wpfleger96 also requests changes (4 of the last 100 merged PRs, e.g. #10464, #10484).
Recurring findings (#7991, #7121, #4741, #6583, #7261, #7756, #2633, #2968):
- **Edge-case correctness:** races, lifecycle (work outliving teardown), two processes or turns
  overwriting each other's state, recovery paths that delete newer data.
- **Falsifiable tests:** a regression test must fail without the fix and exercise the real
  path; "can pass without exercising repair" is a blocker.
- **Error classification:** each failure maps to the right user-facing category (a storage
  failure must not surface as "sign in again"); don't lose the underlying message.
- **Subprocesses:** check exit status and stderr, not only stdout.
- **Required CI on every platform** (incl. Windows) green; the PR's own new tests failing blocks.
- **`unsafe`:** needs explicit maintainer authorization, and SECURITY.md/CONTRIBUTING must match.
- **Rolling upgrades:** old relay pods and older clients against the new schema, event or lease
  format, and what a rollback does (#10430, #10436, #10562).
- **Bounded database work:** queries that scan past their limit on real partitions, or rescan per
  channel or delivery (#10477, #10593, #10598).
- **Big PRs** get "structurally blocked"; keep them focused and rebased.

Etiquette among contributors: don't open a competing PR. If someone already has one, build on
it (a PR against their branch, or a review comment), keep their authorship, and credit them.
Downstream (nixpkgs) can carry their commits with `fetchpatch2` meanwhile.

## 7. After opening
- Advisory `Flake check (…)` lanes rerun the tests a PR changed ten times with retries off
  (`CONTRIBUTING.md`, #8613). Not required to merge, but a failing repetition is usually a race
  worth fixing before review.
- Outside PRs only get the DCO, Semgrep and zizmor checks. The main CI (builds, tests, relay E2E)
  sits in `action_required` until a maintainer approves it (#10617, #10644), although
  `CONTRIBUTING.md` says it runs automatically. The Codex security review needs a comment
  `@buzz-security-review <head SHA>` from someone with write access (#8071). That is normal, not a
  failure.
- Merging (`main` rulesets, 2027-01-01): a code owner approves after the last push, the org's
  latest-commit approval check passes (`block-org`), then the merge queue squashes (#10232).
- Expect weeks to months, or nothing. None of the last 300 merged PRs (since 2026-12-02) came from
  outside; the 5 from forks were by people with write access. In the sample before, 12 of 300 did
  and took 6 to 75 days (median about 8 weeks). Internal PRs merge in a median of 16 hours. The
  maintainer triaging outside PRs (ngthuydiem) validates the fix before and after with concrete
  commands (#7998, #2669, #7619), so put copy-paste reproduction steps and the expected
  before/after output in `### Testing`.
- Independent confirmation helps: a linked issue where others reproduced the bug on their
  platform (#3700, #5600).
- Don't ping individuals or teams. If nothing moves for a couple of weeks, open one issue
  that lists the related PRs and asks for triage.
- Official channel: the **Buzz community** (a Buzz community, not Discord; invite link in
  `README.md`, section "Community"; it replaced the feedback community on 2026-11-20, #9797).
  block/buzz-app#6056 reports that invite expired (2026-12-21, no staff reply). Block's Discord invite is
  dead (2026-10-22). One short message there, sent by Martin, after the triage issue.
- Keep the PR mergeable: rebase when it conflicts with `main` (triagers resolve conflicts
  otherwise, #2255). Before any review, force-pushing is fine; **once a review started, push new
  commits instead** (`CONTRIBUTING.md`: "don't force-push during review").

## Review checklist
For the review before ready (`upstream-contributing`, section 6; `AGENTS.md` requires it):
- `AGENTS.md`'s Review-Proven Rules (section 0), one by one against the diff.
- Regression test fails on `main` and passes on the branch, through the production seam
  (section 2); `TESTING.md` followed.
- A value written into another program's input (the git hook's `#!` line, a shell command, a
  URL) is validated against that program's rules, with a test through the real program
  (`upstream-contributing`, section 2; #8071: a path with a space passed config and broke the
  hook).
- Docs: a new relay setting shows up in the regenerated `docs/relay-settings.md`; event kinds and
  endpoints per the CONTRIBUTING how-tos; Upgrade notes when operators must act (section 2).
- Migrations and schema: `docs/database.md` rules, timestamp name, every schema location updated,
  `just migration-lint` and `just scope-lint-check` clean, old relays safe during a rollout.
- Style (section 3): no `unwrap()`/`expect()` outside tests, `#![deny(unsafe_code)]`, `thiserror`
  vs `anyhow`, `tracing` fields, no banned raw calls; fmt and clippy per touched crate.
- Commits: Conventional Commits, DCO sign-off only after Martin's review.
- Body: Summary, Related issue ("none found" if so), Testing with copy-paste steps and expected
  before/after output; `buzz-review-completed` only after Martin tested it himself (section 5).
