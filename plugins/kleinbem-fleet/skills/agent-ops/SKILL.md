---
name: agent-ops
description: >-
  How an agent runs long work in the kleinbem fleet: watching builds and CI so
  failures are reported unasked, polling without rate limits or YubiKey
  popups, local build priority on nixos-nvme, waiting productively, shell
  traps, answering CodeRabbit so PRs merge, and verifying with real builds.
  Load before starting builds, CI runs, background jobs or waits, and after
  opening a kleinbem PR.
---
# Running long work in the kleinbem fleet

## Watch every job, report failures unasked

- Every running job (GitHub run, local build, Orin build, a subagent's run too) has one
  background watcher in the main session. It exits at the first failed job or when the job is
  done; then report right away and restart it for whatever still runs. Martin should never have
  to ask to learn that something broke.
- Watch per job (a failed matrix job), not only a run's overall status.
- Only say "the watcher reports it" while one is actually running.
- A watcher is a plain loop and costs no tokens while it waits:
  `while true; do <check>; if <done-check>; then echo EVENT …; break; fi; sleep 300; done` as a background
  Bash call. Don't `disown` it: the notification comes from the shell ending.
- After a green run that goes into a PR, triage the log's warnings too (see
  `nixpkgs-contributing`); watchers stop on errors only.

## Polling without side effects

- One slow loop for all GitHub runs (`gh run view <id> --json status,conclusion,jobs` every
  2–5 min). Parallel `gh run watch` loops trip GitHub's secondary rate limit (403 with core quota
  left); on a 403, stop all gh calls for 2 minutes.
- Never poll a host with repeated ssh: every attempt raises a YubiKey PIN popup. Wait with
  `ping -c1 -W2 <host>` or `timeout 3 bash -c '</dev/tcp/<host>/22'`, then one ssh call. A single
  long-running ssh that waits on the host side (`while systemctl --user is-active -q <unit>`) is
  fine. `just access::grant-notouch <host>` (run by Martin) gives 24 h of touch-free ssh.
- Run long remote builds as `systemd-run --user --unit=<name> --collect` so they survive the ssh
  session.

## Local builds on nixos-nvme

- 8 cores, 62 GB RAM, zram plus 10 GB disk swap, swappiness 150; the nix-daemon runs at idle CPU
  priority with max-jobs 3, cores 6. Don't raise those.
- Run cargo and other local builds the same way: `chrt --idle 0 ionice -c3 cargo … -j 4`.
- Before a heavy build check `free -h`, `swapon --show`, `/proc/pressure/memory` and `df -h /home`.
  If swap is nearly full, find what holds it (per-process `VmSwap`), tell Martin, and start only
  when there is room; a full swap at a build peak freezes his desktop. If `/home` has less than
  25 GiB free, clear stale target caches or tell Martin before compiling (a full `/home` causes
  SIGBUS crashes across the desktop).
- Checks and full builds go to GitHub runners; the workstation is for builds that need its store,
  hardware or a built binary. Use every machine that's free, but never two heavy local builds at
  once.
- Build with `--no-link`, or put the out-link in the session scratchpad. Never leave `result*`
  links in `~/.cache` or `$HOME`: each one is a GC root, and 47 of them once kept 50+ GiB of old
  test builds alive (one was a whole older nixos-nvme system). Keep a root only when something
  must outlive the session, name it after what it's for, and tell Martin so he can drop it.
- Never put store paths into PATH by hand (`~/.local/bin/x -> /nix/store/…`): the link has no root,
  shadows the system's version and breaks after the next GC. Install through nix-config.

## Waiting productively

- While something builds, pick the next open task that doesn't depend on it and doesn't compete
  for memory.
- Estimate durations from the last comparable run. GitHub times are UTC; give Martin times in
  Irish time.
- Keep multi-day work out of the scratchpad (`/tmp` is tmpfs, wiped on reboot): worktrees next to
  the clone, logs in `~/.cache`, drafts in Obsidian.
- Big things never go to the scratchpad either: `/tmp` is an 8 GB tmpfs shared by every session.
  Cargo targets (`CARGO_TARGET_DIR=~/.cache/cargo-targets/<repo>`, reused per repo rather than
  minting a fresh directory per task), toolchains and clones go under `~/.cache`; on `nixos-nvme`,
  `HF_HOME` lives on `/mnt/data/cache/huggingface` and a weekly timer reaps Cargo artifacts
  untouched for 14 days. On 2026-10-29 a 2.5 GB model and two build targets in old sessions' scratchpads
  filled it, and every session's tool output failed with ENOSPC. Delete your own scratchpad's
  large files when done. Tools that build next to their input count too: ESPHome puts `.esphome/`
  (about 1 GB for a P4) beside the YAML. Keep the YAML where it is (relative `!include`,
  `!secret` and local components resolve from there) and set `esphome: build_path:` to an
  absolute path such as `/home/martin/.cache/esphome-builds/<device>`: ESPHome doesn't expand
  `~`, so a literal `~/...` lands next to the YAML again (2026-10-30: a P4 build in the
  scratchpad hit ENOSPC at the last link step).
- Claude Code (2.x as of 2026-10-30) doesn't remove a session's scratchpad when it ends. A user
  tmpfiles rule (nix-config `ai-agents.nix`) ages out anything under `/tmp/claude-<uid>`
  untouched for 3 days, so nothing that has to outlive a pause belongs there. It covers only
  that path, not a `CLAUDE_CODE_TMPDIR` set elsewhere.
- Start every background job as a tracked task (the tool's background option), never with `&` or
  `disown`: an untracked job sends no notification, and a second watcher for the same thing is
  the result.

## Shell traps

- `pgrep -f`/`pkill -f` with a pattern written in the same command line matches the calling
  shell (`bash -c '<command>'`): a wait never ends, `pkill` kills the shell (exit 144). Wait on a
  PID (`while kill -0 $pid`) or a log marker, or use a character class (`"[n]ix-build"`). The
  same over SSH: `ssh host 'pkill -f …'` kills the remote shell (exit 255). Kill by PID.
- Under `set -euo pipefail`, `VAR=$(cmd_expected_to_fail | grep …)` aborts the script; wrap it:
  `(cmd 2>&1 || true) | grep …`. A script that `git add`s internally needs `git diff HEAD --quiet`
  to detect changes.
- `! cmd` never fails a script under `set -e` (also in nixpkgs `runCommand` tests); write
  `if cmd; then echo "unexpected success" >&2; exit 1; fi`.

## Find the cause before the PR

- Every kleinbem PR auto-merges once green, so opening one is merging it. Know why something
  fails before changing how it works.
- One host's symptom isn't a fleet finding. Check the same thing on the other hosts first (one
  `ssh` loop; no-touch grants make it free). If they're fine, the cause is in that host's config
  or hardware, and so is the fix.
- Try the one-off manual fix first: how it behaves points at the cause. On nixos-nvme, chrony had
  0 RTC samples and the clock sat at 2021. Swapping chrony to `rtcsync` fleet-wide (nix-config
  #355) was wrong: `acpi_tad` held rtc0, `hwclock --rtc /dev/rtc1` worked, the other five hosts
  trimmed fine, and the fix was blacklisting one module on one host (#356).

## CodeRabbit reviews on request

Public kleinbem repos require the `CodeRabbit` check and resolved conversations (github-config
#30). Config: `kleinbem/coderabbit`. The free plan gives about one review per hour per repo and
author; a rate-limited review passes the check, so the PR merges unreviewed. So reviews are
opt-in: only PRs labelled `cr-review` get one, the rest report `skipped` and merge.

- Add `--label cr-review` to `gh pr create` when a review is worth the hour: new logic or
  behaviour, security, secrets or access, fleet-wide or cross-repo effects, a larger refactor, or
  code you aren't sure of. Skip it for docs, wording, version bumps and changes Martin already
  reviewed. When unsure, label it. fleet-lint fails a PR that touches `.github/`, `*.tf`, sops,
  or secret, SSH, firewall, network, auth or TLS paths without the label: add it and re-run.
- In a busy repo, fold small related changes into one labelled PR, and don't label a second one
  there while the first review is still running. Check `cr-steward free <owner>/<repo>` (on `PATH`
  in the workspace devshell; dashboard at `https://steward.kleinbem.dev`) before labelling if
  unsure. When a `cr-review` PR is rate-limited, `coderabbit-steward` auto-enqueues it, re-applies
  `cr-review` once budget frees up, and posts an advisory `cr-steward` check run on the PR head.
- A labelled PR doesn't get `gh pr merge --auto` at creation: run `pr-wait <n>` (`kleinbem/coderabbit`
  `bin/`, on `PATH` in the workspace devshell) as the background watcher instead of a hand-rolled
  `gh pr view` loop. Rate-limited (`NEUTRAL`) and zero-finding reviews never create a `.reviews[]`
  entry; `pr-wait` inspects the CheckRun and `.comments[]` and exits once the review finishes
  (`coderabbit-steward` handles the rate-limit re-trigger automatically via `cr-review`, while
  `pr-wait` remains the local watcher and fallback if the steward is unavailable).
- Pushes after the review aren't reviewed by CodeRabbit (incremental reviews are off, the check
  reports `skipped`), though Revue still reviews them. Before a push that changes more than the
  review's own fixes, run `gh pr merge <n> --disable-auto`; then push, comment
  `@coderabbitai review`, run `pr-wait <n>`, and re-arm once that review is handled. Adding the
  label to an armed PR later: disarm it first the same way.
- Once `pr-wait <n>` reports the review finished, handle every thread: fix it and reply with the
  commit, or reply with the evidence why not. Resolve it either way. Your replies teach CodeRabbit,
  so it doesn't repeat the same false alarm. Then arm `gh pr merge <n> --auto` and watch it to
  completion with `pr-wait --until-merged <n>` (use `pr-wait --until-merged <n>` directly on
  unlabelled PRs): it exits right away on red CI, new unresolved threads (e.g. Revue on a fix
  push), or a PR stuck `BLOCKED` after green checks.
- Push the fix and check the PR head is that commit or a descendant of it
  (`gh pr view <n> --json headRefOid`; GitHub can lag a few seconds) before you resolve anything. The last resolved thread clears the gate, so an armed PR merges right then,
  without the fix (nix-config#466: fixes had to follow in #468).
- Also read the review body. Findings outside the diff land there, not in a thread, so the gate
  doesn't see them: handle them the same way and answer in a PR comment.
- A Major finding you can't settle with evidence goes to Martin. Don't resolve it to get the merge.
- List open threads: `gh api graphql -f query='{repository(owner:"kleinbem",name:"<repo>"){pullRequest(number:<n>){reviewThreads(first:100){pageInfo{hasNextPage endCursor} nodes{id isResolved comments(first:1){nodes{path body}}}}}}}'`.
  If `hasNextPage` is true, ask again with `after:"<endCursor>"`: the gate counts every thread.
  Resolve one: `gh api graphql -f query='mutation{resolveReviewThread(input:{threadId:"<id>"}){thread{isResolved}}}'`.
- A requested re-review brings new threads: answer them all again before walking away.
- Bot PRs and bot pushes report `skipped`. If a PR merged unreviewed, say so in your report.
- Private repos (kleinbem-secrets, mesh-llm-gpu) have no CodeRabbit.
- A review of whole files rather than a diff (a package, a script, a whole repo; also in a fork
  like `kleinbem/nixpkgs` for upstreams without CodeRabbit): `cr-full-review open <paths>`, then
  `wait <url>` and `close <url>` (`kleinbem/coderabbit` `bin/`). The PR's base is an empty tree;
  findings land in `~/.cache/cr-full-review/` and get fixed in normal PRs.

## Verify with real builds

- GPU tests on orin-nano (JetPack 7, CUDA 13): nixpkgs' default CUDA matches its driver. Set
  `config.cudaCapabilities = [ "8.7" ]`; no `cudaPackages` override.
- Eval isn't verification: build the narrowest derivation that runs the check (for sops-nix,
  `config.system.build.sops-nix-manifest`; for module docs, the NixOS manual; for packages, their
  tests).
- `builtins.getFlake` inside `--expr` ignores `--override-input` and reads the committed lock
  (upstream: NixOS/nix#9154). Test
  uncommitted cross-repo changes with a `.#` installable plus `--override-input <input> path:../<repo>`:
  `path:` takes the directory as it is, while a plain path or `git+file:` leaves out untracked files.
- When CI says "1 dependency failed" and the log buffer hides which: instantiate the package at
  the toplevel's nixpkgs rev, walk its inputs and check `https://cache.nixos.org/<hash>.narinfo`
  (404 = Hydra never built it), confirm on Hydra (`/jobset/nixos/unstable/evals`, then
  `/eval/<id>/job/nixpkgs.<attr>.<system>`). Or rebuild on the device:
  `nix copy --derivation --to ssh-ng://<host> <drv>`, `nix build --dry-run '<drv>^*'`, then
  `nix build --keep-going -L --max-jobs 1 '<drv>^*'`.
