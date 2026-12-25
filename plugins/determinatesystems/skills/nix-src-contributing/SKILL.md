---
name: nix-src-contributing
description: Use when preparing a bug report, issue, PR or comment for DeterminateSystems/nix-src (Determinate Nix, the downstream fork of NixOS/nix, C++), or when running a Determinate Nix release on NixOS to reproduce a bug; covers the absent AI policy and the AGENTS.md trailer rule, the bug template and what staff ask reporters for, nix-src versus NixOS/nix, the public binary cache, CI for fork PRs, release cadence and version mapping, how outside issues and PRs fare, and our setup.
disable-model-invocation: true
---

# DeterminateSystems/nix-src Contribution Workflow

Layer 3 of 3: read `upstream-contributing` and `determinatesystems-org` first (as files,
`~/.agents/skills/<name>/SKILL.md`). This skill holds only what is specific to nix-src and wins
where they differ.

Sources of truth in the repo: `README.md`, `CONTRIBUTING.md`, `AGENTS.md`,
`.claude/skills/{downstream,upstream,release-notes}/SKILL.md`,
`.github/ISSUE_TEMPLATE/{bug_report,feature_request,installer,missing_documentation}.md`,
`.github/PULL_REQUEST_TEMPLATE.md`, `.github/STALE-BOT.md`, `.github/stale.yml`,
`.github/workflows/{ci,build,propose-release}.yml`, `.github/release-notes.sh`, `.version`,
`.version-determinate`, `doc/manual/source/release-notes-determinate/`. Rulesets:
`gh api repos/DeterminateSystems/nix-src/rulesets`. No `CODEOWNERS`, no `SECURITY.md`, no
`CLAUDE.md` (renamed to `AGENTS.md`, ed54370fc), no `.coderabbit.yaml`, no issue-template
`config.yml` (blank issues allowed). As of 2026-12-25 (`main` 9681808, latest release v3.26.0).

LGPL-2.1, a GitHub fork of NixOS/nix, default branch `main`, about 100 stars, 45 open issues, 34
open PRs. `README.md` calls it "a downstream distribution of Nix", "continuously rebased" against
upstream. In the history upstream arrives through "Sync with upstream <version>" PRs (#792:
2.35.6, #816: 2.36.1) and cherry-picks; the locked draft PR #165 "Upstream tracking" shows the
diff. Eelco Dolstra (`edolstra`) wrote 239 of the last 300 merged PRs and merged 259.

**Inherited from upstream, not this repo's rules:** `CONTRIBUTING.md`, `HACKING.md`,
`maintainers/*.md` and `doc/manual/source/development/` are NixOS/nix's texts: they name the Nix
team, its meetings, the Matrix room and the NixOS/nix tracker and security policy. Determinate's
own: `README.md`, `AGENTS.md`, `.claude/skills/`, the issue templates, `STALE-BOT.md`, the
workflows and `release-notes-determinate/`.

## 0. Hard rules that decide the agent's role

- **No AI policy; no disclosure (not required).** The upstream "Automation/AI policy" is not in
  this repo. The 2.36 sync brought it in and commit e0b03bd0 (2026-12-08, in #816) removed it:

  > It is upstream's policy for contributions to NixOS/nix and doesn't apply to Determinate Nix.

  `git grep -i -E 'Automation/AI|human-authored'` on `main` finds only
  `.claude/skills/upstream/SKILL.md`, which is about PRs sent to NixOS/nix. Upstream's
  "human-authored" rule does not hold here: the agent drafts, Martin reviews and posts.
- **`AGENTS.md` is the rule set for agents.** On trailers:

  > Use "Assisted-by:" instead of "Co-Authored-By:" for the Claude trailer in commits.

  So agent-written commits carry `Assisted-by:` and no `Co-Authored-By:` (this replaces the
  trailer our tools add by default). Shapes in merged commits:
  `Assisted-by: Claude Opus 5.5 <noreply@anthropic.com>` (the usual one),
  `Assisted-by: Claude Code (Claude Opus 5.5)`. It also says: no PR unless prompted; PR
  descriptions concise, detail in commit messages. Its branch and push lines (`detsys` remote)
  are for people with write access; we use the fork.
- Issue bodies, PR bodies and comments: no trailer or footer rule. PR bodies ending in
  "🤖 Generated with Claude Code" merge, from staff (#870) and outsiders (#823); none is needed.
  Agent use is routine: 144 of `edolstra`'s 166 non-merge commits since 2026-11-01 carry
  `Assisted-by:` (`git log --since=2026-11-01 --no-merges --format='%an|%(trailers:key=Assisted-by,valueonly)'`).
- **No issue-first rule.** Outside fixes merge without an issue (#859, #822). No CLA, no DCO.

## 1. Before starting (and before filing a bug)

- **Right tracker.** Bugs in `nix` under Determinate Nix go here: the templates are Determinate's
  (they ask for `determinate-nixd version` and link `manual.determinate.systems`).
  `CONTRIBUTING.md` still sends bug reports to NixOS/nix; that is the inherited text. In the last
  40 outside issues staff sent none to NixOS/nix. Where a bug was also upstream, the maintainer
  fixed both himself (#447: nix-src#464 and NixOS/nix#15889).
- A report for NixOS/nix must reproduce with upstream's own binary (`nix --version` prints
  `nix (Nix) …`; here `nix (Determinate Nix 3.25.0) 2.35.6`) and follows `nix-contributing`.
  Outside requests here to port an upstream fix got no staff answer (#750, #395). Search both
  trackers with the error text and the command name.
- **Reproduce on the latest release first.** The most frequent staff reply is "update and try
  again" (#820, #677, #553, #439). Releases come about weekly (section 7).
- **Say what upstream Nix does on the same base version.** Reporters supply it unasked: #773
  (table: Determinate Nix 3.24.2 against upstream 2.35.3; fixed by #815), #589 (`nix run
  nixpkgs#nix` against `nix run github:DeterminateSystems/nix-src`; answered "intended"), #533
  (fixed by #538), #857 (open). Staff did not ask for it in the sample.
- **Say whether `lazy-trees` is on.** `determinate-nixd` writes a `nix.conf` that enables it
  (`grahamc`, #328); the CLI's own default is off. Reports state it (#773: "Setting
  `lazy-trees = false` doesn't help"). The installer also enables parallel evaluation
  (`eval-cores`; comment in `build.yml`).
- **A reproducer that starts from nothing:** a script from an empty directory (#773) or a
  minimal `flake.nix` (#857). Staff ask for a small reproducer when it is missing (#334), for how
  Nix was built (#818), for a stack trace on crashes (#439).

**Bug report template** (`bug_report.md`, Markdown, adds label `bug`; nothing is enforced, and
24 of the last 40 outside issues carry no label):

| Section | What it asks |
|---|---|
| `## Describe the bug` | clear description; package or NixOS problems go to NixOS/nixpkgs |
| `## Steps To Reproduce` | numbered steps |
| `## Expected behavior` | what should happen |
| `## Metadata` | output of `determinate-nixd version`, then output of `nix --version` |
| `## Additional context` | anything else |
| `## Checklist` | two boxes: "checked latest Determinate Nix manual", "checked open bug issues and pull requests for possible duplicates" |

Other templates (`feature_request.md`, `installer.md`, `missing_documentation.md`) end in the
same Checklist; read the file before using one.

## 2. Designing the change

- C++23 features are allowed (`AGENTS.md`). The inherited `doc/manual/source/development/cxx.md`
  and `cli-guideline.md` describe the code style.
- `edolstra` proposes the simpler design and the PR follows it (#849: drop the wrong lambda name
  instead of fixing it). He has comments removed that repeat the header's documentation (#714).
- No release-note file to write. `.github/release-notes.sh` builds
  `release-notes-determinate/v<version>.md` from PR titles at release time and staff edit it,
  reading each PR's "Motivation" for the user-visible effect (`.claude/skills/release-notes`).
- A change taken from NixOS/nix: cherry-pick with `-x`, keep author and trailers, end the
  Motivation with "Cherry-picked from https://github.com/NixOS/nix/pull/N."
  (`.claude/skills/downstream`).

## 3. Building and validating on NixOS

- **Run a release without installing or building** (verified 2026-12-22, x86_64-linux, host Nix
  2.35.6; 20 paths, 56 MiB, all substituted):

  ```bash
  nix run -j0 github:DeterminateSystems/nix-src/v3.25.0 \
    --option extra-substituters https://install.determinate.systems \
    --option extra-trusted-public-keys 'cache.flakehub.com-3:hJuILl5sVK4iKm86JzgdXW12Y2Hwd5G07qKtHTOcDCM=' \
    -- --version        # nix (Determinate Nix 3.25.0) 2.35.6
  ```

  `flake.nix` has no `nixConfig`, so without the two options Nix builds from source: never start
  that on the PC. `-j0` makes a cache miss fail instead of build. The options need a trusted
  user. The key is in nix-installer's `src/action/common/place_nix_configuration.rs`.
  `cache.nixos.org` has no such path; `cache.flakehub.com` answers 401 without a login. Checked
  for the v3.25.0 tag only: other tags (also v3.26.0, the latest), `main` and aarch64 are
  unverified.
- **That is the CLI alone.** No `determinate-nixd`, so `lazy-trees` is `false`
  (`nix config show lazy-trees`); set `NIX_CONFIG='lazy-trees = true'` to match an installed
  Determinate Nix. Evaluation and fetching run in the client, store operations go to the host's
  daemon (upstream Nix on the fleet). Write in the report which client and which daemon ran.
- **Upstream comparison:** the same command with upstream Nix of the release's base version
  (v3.26.0: 2.36.1, `nixpkgs#nixVersions.latest`; v3.25.0: 2.35.6, the fleet's own Nix; map in
  section 7).
- **A real Determinate Nix install:** a GitHub runner with
  `DeterminateSystems/determinate-nix-action@v<version>`, or the installer script in a
  `run.yml` dispatch of kleinbem/mesh-llm-ci (`curl … https://install.determinate.systems/nix |
  sh -s -- install --no-confirm`, then source `nix-daemon.sh`; about 2 minutes a run). `determinate-nixd version` exists only
  on an install (`Determinate Nixd daemon version: 3.18.1` and a client line, #553). For a
  `nix run` reproduction, write under Metadata that `determinate-nixd` was not involved.
- **Building the source (PR case):** heavy, so a GitHub runner, one build at a time. The
  commands are in `AGENTS.md` ("Building and testing Nix": `./packaging/nix-make#release.nix`,
  `#release.nix-all-tests`, `#test-runner`, `debug-fast`); format with `./maintainers/format.sh`.
  Build the flake `.` or `./packaging/nix-make`, never `./packaging/secure-packages`: that one
  needs "a private flake dependency that external (fork) contributors can't access" (`ci.yml`).

## 4. Commits

- Subject `<Component>: <Sentence>` or a plain sentence, capital after the colon:
  `ProgressBar: Don't redraw after writing to a pipe`, `nix top: Support suspending with Ctrl-Z`,
  `libexpr: Add thread-local high-water marks`, ``Fix debugger crash on a `with` of a non-attrset value``.
  No Conventional Commits (one `fix: …` from a fork merged, #859).
- **Merge commits** through the merge queue: every commit lands on `main` as written, under
  "Merge pull request #N from <owner>/<branch>". Each commit stands alone; rebase for a clean
  history (`CONTRIBUTING.md`).
- The detail and the why go in the commit body, not the PR (`AGENTS.md`). Trailer: section 0.

## 5. Pull request

- Template: `## Motivation` (why; the bug or feature; linked issues) and `## Implementation`
  (approach; alternatives for invasive changes; reading order for large ones). Keep both, short.
- The title becomes a release-notes line (section 2): a sentence a Nix user understands.
- Base `main`. CodeRabbit appends "Summary by CodeRabbit" to the body; leave it.

## 6. CI and bots

- `ci.yml` runs on `pull_request`, pushes to `main`, `merge_group` and releases. A fork PR gets
  `eval` (`nix flake show`, zizmor) and `build_{x86_64-linux,aarch64-linux,aarch64-darwin}_no_dsp`,
  each with `build`, `build_static`, `test` (`nix flake check`), `nix_make` (functional tests) and
  `manual` (#859's check runs). VM tests and `flake_regressions` (matrix `lazy-trees = true`,
  `lazy-trees = false`, `eval-cores = 24`) are skipped on fork PRs and run in the merge queue.
- **Fork runs can wait for staff approval:** two `action_required` runs from one fork, on
  2026-11-30 and 2026-12-18
  (`gh api 'repos/DeterminateSystems/nix-src/actions/runs?status=action_required'`). Whether
  every outside contributor's runs wait is unverified.
- Ruleset `detsys-main`: required checks `success` and `eval`, one approval, "extra approval for
  unattributed changes", merge queue (method merge, all green, up to 5). Ruleset "Protected
  Branches" also covers `main`: approvals are dismissed on push and the last push needs approval.
- CodeRabbit (check `CodeRabbit`) reviews some PRs with inline threads (#849, #714; the authors
  answered each) and posted no review on others (#859, #823).
- Labels come from the templates (`bug`, `documentation`) or staff; no labeler workflow runs.
  `flake-regression-test` and `upload to s3` trigger extra CI on same-repo PRs only.
- Stale: `.github/stale.yml` (probot-stale: label after 180 days, never closes); nothing carries
  `stale` on 2026-12-22, so whether the app runs is unverified.

## 7. What the history shows

Measured 2026-12-22. Staff here means `edolstra`, `cole-h`, `grahamc`, `lucperkins` (authors of
same-repo PRs) and the public org members.

- **Outside issues, last 40** (2026-03-12 to 2026-12-15): 15 got a staff comment; hours to the
  first one: 0, 0, 0, 0, 1, 10, 19, 21, 82, 167, 172, 332, 421, 578, 593 (median 21). 17 are
  closed: 15 by `edolstra`, 2 by the reporter; 16 as completed, 1 as not planned. 9 were closed
  with no staff comment at all, by the fix PR (#803 by #807 in 9 h, #776, #773 by #815, #500,
  #412). Hours from opening to a staff close: 9 to 897, median 306 (13 days). 23 are open, 16 of
  them without a staff comment (#857, #801, #707).
  `gh api --paginate 'repos/DeterminateSystems/nix-src/issues?state=all&per_page=100' --jq '.[] | select(.pull_request == null) | [.number, .user.login, .state, .created_at] | @tsv'`,
  then `issues/<n>/comments` and `issues/<n>/timeline` per issue.
- **How staff answer,** besides "try a newer version": "known issue" (#802); "intended
  behaviour" with the reason (#589); "fixed in <PR>, in the next release" (#533); months later
  "This is fixed in Determinate Nix 3.x" (#393, #383). A fix can land with no comment at all.
- **Fork PRs:** 24 merged in the repo's history (692 merged PRs since 2025-03-05), 4 of the last
  40 merged. Hours to merge, all 24: 2, 5, 9, 13, 14, 16, 17, 20, 20, 23, 24, 52, 91, 117, 117,
  119, 138, 242, 287, 287, 318, 485, 626, 688 (median about 24). 15 fork PRs are open, the oldest
  from 2026-01 (#310).
  `gh pr list -R DeterminateSystems/nix-src --state merged --limit 900 --json createdAt,mergedAt,isCrossRepository --jq '[.[] | select(.isCrossRepository) | (((.mergedAt|fromdate) - (.createdAt|fromdate))/3600|floor)] | sort | join(",")'`
- **Mergers,** last 300 merged PRs: `edolstra` 259, `cole-h` 18, the release bot 18, `grahamc`
  5 (last 40: 35, 0, 2, 3). Human review comments are few and short (#714, #650).
- **Closed fork PRs** (5 in the last 200 closed): rebuilt by staff as their own PR and closed
  with thanks (#824 to #834, #764 to #847, #699 to #705), declined with the reason (#772: the
  bug is in the log consumers), opened by mistake (#828).
- **Releases:** 12 from v3.23.0 (2026-10-01) to v3.26.0 (2026-12-23), about one a week, as
  "Release v3.x.y" PRs from `propose-release.yml`. Fixes ship in the next release (#533) and
  reach users through `determinate-nixd upgrade` (#439), the installer and
  determinate-nix-action's tag of the same version.
- **Version map:** `.version-determinate` is the Determinate Nix version, `.version` the upstream
  base. v3.21.0: 2.34.6; v3.22.0: 2.35.1; v3.23.0: 2.35.2; v3.24.0 and v3.24.1: 2.35.3; v3.24.5
  and v3.25.0: 2.35.6; v3.26.0: 2.36.1 (#816).
  `gh api 'repos/DeterminateSystems/nix-src/contents/.version?ref=<tag>' --jq .content | base64 -d`

## 8. Our setup and current threads

- No fork, no clone, no earlier issue or PR from `kleinbem` in the org (2026-12-22). For a PR:
  clone to `~/Develop/github.com/DeterminateSystems/nix-src` with jj, `origin` upstream, `fork` =
  `kleinbem/nix-src` (the name is free).
- Fleet hosts run upstream Nix 2.35.6 from nixpkgs. Only CI runs Determinate Nix: kleinbem/actions
  `nix-setup` installs it with `DeterminateSystems/determinate-nix-action`, pinned to v3.24.5.
- **First contact, planned bug report (drafted, not filed; Martin files it):**
  `nix flake archive --dry-run` fails for every flake reference with
  `error: cannot compute store path for unlocked input '…'`. First seen in kleinbem/nix-config's
  sync-docs workflow (3.24.1). Tracked in kleinbem-dev/nix-surveyor#15; the workaround is
  `store_path()` and `lock_tree()` in nix-surveyor's `revdeps.py`.
- Reproduced 2026-12-22 on v3.25.0, installed by the installer script on a GitHub runner
  (`run.yml` in kleinbem/mesh-llm-ci, runs 51062619772 and 51063219321): a three-line flake in a
  fresh git repo, also dirty, shallow, `path:`, with one input and `github:NixOS/templates`;
  `lazy-trees` true or false; still after a non-dry-run `nix flake archive`. Upstream 2.35.6,
  2.36.1 and 2.37pre print the path on the same runner and repo. The dry-run branch of
  `CmdFlakeArchive::run` calls `computeStorePath`, and the root's locked ref has no `narHash`
  here (read from the source, not debugged).
- **Rerun on v3.26.0 before filing** (released 2026-12-23; staff's first answer is "update").
  Its release notes don't mention the bug, and the dry-run branch still calls `computeStorePath`
  on `main` (9681808); no issue for it in nix-src on 2026-12-25.
- Searches on 2026-12-22 in nix-src and NixOS/nix for the error text, "flake archive" and
  "unlocked input" found no duplicate. Hits that are not duplicates: #354 (merged, provenance for
  unlocked inputs), #98 (merged, input caching in dry-run mode), #579 (open PR, sparse lock files).

## Review checklist

- The bug reproduces on the latest release; the report shows that run's `nix --version`
  (sections 1, 3).
- The report says what upstream Nix of the same base version does and whether `lazy-trees` was
  on (section 1).
- The reproducer runs from an empty directory with the commands as written (section 1, #773).
- Metadata has the `determinate-nixd version` output, or says the CLI ran alone and against
  which daemon (section 3).
- The text follows this repo's template and carries no disclosure line (section 0).
- PR: agent-written commits carry `Assisted-by:` and no `Co-Authored-By:` (`AGENTS.md`).
- PR: `./maintainers/format.sh` is clean; the flake `.` builds and passes its tests on the head
  (section 3).
- PR: each commit stands alone under a `<Component>: <Sentence>` subject; the title reads as a
  release-notes line (sections 4, 5).
