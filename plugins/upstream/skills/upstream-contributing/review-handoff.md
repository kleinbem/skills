# Review handoff: template

Used by `upstream-contributing`, section 6. The author session copies this to
`~/.cache/<repo>-<N>-review-handoff.md` (e.g. `nixpkgs-574877-review-handoff.md`), fills in every
field, and gives Martin the prompt at the end. Write "none" or "not done" rather than leaving a
field out, so the reviewer doesn't go looking.

---

# <owner>/<repo> #<N> (<short name>): review before ready

Review only: don't edit, commit, push or comment anywhere. Read `upstream-contributing`,
`<org>-org` and `<repo>-contributing` first (`~/.agents/skills/<name>/SKILL.md`).

**What to review**
- PR: <URL>, <draft / ready since <date>, no human review yet / reviewed by …>
- Branch `<branch>`, head `<full or 12-char SHA from git>`, worktree `<path>`
  (or: not pushed yet, fork branch `<branch>`, compare URL)
- Title: `<title>`
- Body: `<path to the posted or planned body>`
- Commits (`<sha> <subject>` each, and why any commit belongs to another PR as well)
- Files touched

**History**
- Earlier review rounds: where the findings are, and which ones were fixed (the reviewer verifies
  each one is really fixed)
- Decisions on purpose, so the reviewer doesn't re-litigate them (pins, scope cuts, deferred work,
  with the reason)
- Earlier findings that were rejected, each with the reason, and the line "raise them again only
  with new evidence" (otherwise every new reviewer brings them back)

**Done, with evidence**
- Checks and CI runs (run IDs, per platform, at which head; a different head counts only if the
  tree is identical)
- Builds and runtime tests (host, hardware, what was exercised, numbers)
- Formatting and linters
- Attribution as committed (trailers per commit)

**Not done**
- What wasn't run or tested, and why

**First, the mechanical checks**
- The repo's check script, so the review spends its attention on what a script can't see:
  - nixpkgs: `nix-check-nixpkgs-pr --log <build log>` from kleinbem/nix-toolbox, run in the worktree
  - Rust: `rust-review` (`cargo doc --no-deps` with `RUSTDOCFLAGS="-D warnings"`, `clippy::pedantic` + restriction lints `unwrap_used`/`undocumented_unsafe_blocks`/`redundant_clone`/`dbg_macro`/`todo` on touched files, `cargo machete`, `cargo llvm-cov --show-missing-lines`, `nix-check-workarounds .`), clean-env test (`HOME=/homeless-shelter`), `cargo mutants --in-diff` / `cargo semver-checks` (local or `mutants-semver.yml` in kleinbem/mesh-llm-ci) on new logic or public library crates, and local `revue diff <base>`
  - Python: `ruff check`, `ruff format --check`, and `pyright` / `mypy --strict`

**Worth checking**
- On a second or later round: "look for what the earlier review missed", with the areas it didn't
  cover (behaviour on restart and upgrade, runtime dependencies, closure size, platforms, update
  scripts, what a maintainer asks on first read)
- On a first round: the repo skill's "Review checklist", plus anything specific to this change
- Every value the change writes into another program's input (a `#!` line, a shell command, a
  URL, a unit or config file): which inputs does the validation accept that the program would
  reject or read differently?

**Output**
Findings ranked by severity (blocker, should fix, nit), each with file:line, the rule or source it
breaks, a suggested fix, and how it was verified: in the built artifact (the rendered manual, the
closure, the binary) where the claim is about one, not only in the source. Then what was checked and found fine. Then open questions for Martin.

---

Prompt for the review session (fill in the two paths):

```
Read <handoff path> and review <owner>/<repo> #<N> as it describes. Load the
upstream-contributing skill, then read the org and repository skills it routes to,
and check against the sources of truth in the checkout. Also review the PR body
<body path>, and verify every fix from earlier review rounds.

Review only: don't edit, commit, push or comment anywhere. Run the mechanical
checks the handoff names first. Report your findings ranked by severity, each with
file:line, a suggested fix and how you verified it, and say clearly what you checked
and found fine. Keep it short.
```
