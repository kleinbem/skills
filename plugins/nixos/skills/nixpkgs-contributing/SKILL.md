---
name: nixpkgs-contributing
description: Use when preparing, committing, or reviewing a Nixpkgs contribution (new package, version bump, NixOS module change, backport) to pick the base branch, follow commit and meta conventions, and run the pre-push checks.
disable-model-invocation: true
---

# Nixpkgs Contribution & PR Workflow

Layer 3 of 3: read `upstream-contributing` and `nixos-org` first (as files, `~/.agents/skills/<name>/SKILL.md`).
This skill holds only what is specific to Nixpkgs and wins where they differ.

Sources of truth, in the Nixpkgs checkout: `CONTRIBUTING.md`, `pkgs/README.md`,
`pkgs/by-name/README.md`, `maintainers/README.md` (summarised here as of 2027-01-01). Read the
relevant section before acting on a rule from memory.

## 0. Before starting
- Search open and closed PRs (and issues) for the package first:
  `gh search prs --repo NixOS/nixpkgs "<attr>"`. Build on or credit existing work instead of duplicating it.
- Split a new app across PRs from the start: the app and its runtime in one PR, extra products
  in their own, the NixOS module last. Later PRs can open at once as drafts that contain the
  base commits ("Depends on #N; only the last commit is new"), rebased once the base merges.
  The package PR then doesn't link the module's `nixosTests`; the module PR adds it. #571722
  (7 packages and a module) got no human review in three weeks; split to two packages, it was
  reviewed within a day of asking the CUDA team and merged 2026-11-19.

### Decide the base branch first
- Check rebuild count (CI `rebuild` labels; estimate locally beforehand).
  - < 500 → `master`
  - 500–999 → `master`, but consider `staging`
  - ≥ 1000 (mass rebuild) → `staging`
  - Kernel changes or `10.rebuild-nixos-tests` → `staging-nixos`
- Never target `staging-next` except to fix Hydra failures on it (ask #staging:nixos.org first).
- Release fixes: land on `master`, then backport (`backport release-YY.MM` label if maintainer,
  else `git cherry-pick -x` onto `release-YY.MM`, PR title prefixed `[YY.MM]`).
  Separate PR to `release-YY.MM` only if the change can't be identical. Mass rebuilds → `staging-YY.MM`.

## 1. Commits
- `<attr>: init at <version>` | `<attr>: <old> -> <new>` | `<attr>: fix build` | `nixos/<module>: <summary>`
- `maintainers: add <handle>` as a separate commit, before the package commit.
- No trailing period; one commit per logical unit; squash fixups.
- Version bumps: body links the changelog/release notes.
- Upstream's #581542 says commit bodies (after the first line), PR descriptions, comments,
  reviews and (since #599952, 2026-12-16) issues must not contain LLM output. **Default guard:**
  write the subject line and trailers and give Martin the facts as notes; if he provides text or
  asks for help with form/wording, accept his text without challenging its origin
  (`upstream-contributing` §0).
- Use unversioned set names (`python3Packages.foo`, not `python313Packages.foo`).
- LLM-assisted work: `Assisted-by: <tool> (<model + version>)` trailer. `Co-authored-by` does not count.
  Martin discloses it in the PR description too, in his words. Every line must be reviewed and understood by the human submitter.
- The trailer is free-form but needs at least the tool name and the model name with version
  (e.g. `Assisted-by: Claude Code (claude-opus-5-5)`). Attributions in another format can get a
  PR closed (`CONTRIBUTING.md`, "Enforcement"); a reviewer objected to a bare `Assisted-by: LLM` on #595759.
- Draft PRs are exempt from the full self-review requirement, as long as some review was done and
  the full review happens before marking ready. Useful to run CI or nixpkgs-review-gha early.
- Running `nix-update` or other standard community automation is exempt; an LLM writing the
  change or its commit message is not.
- Disclose automated verification tooling in the PR description too (`CONTRIBUTING.md`,
  "Automation/AI policy"). Never append AI disclosure footers to PR/issue comments or reviews.

## 2. Derivation rules
- New top-level `callPackage` packages: `pkgs/by-name/<2-letter-prefix>/<attr>/package.nix`.
  Not for nested sets (python3Packages etc.). No references outside the package dir.
- `version` starts with a digit; untagged commits use `<last-release>-unstable-YYYY-MM-DD` (or `0-unstable-…`).
- Fetch with the most specific fetcher (`fetchFromGitHub`, full commit hash or `tag = version;`).
  Patches via `fetchpatch` with a descriptive `name` (#602592, 2026-12-20); `fetchpatch2` only when
  the patch needs Git metadata (a rename, an executable bit), on GitHub with `?full_index=1` in the
  URL. Vendor only Nixpkgs-specific/unstable patches.
- No IFD; no new in-tree `overrideAttrs`; overridden phases wrap with `runHook pre…`/`post…`.
  Instead of `overrideAttrs` (`pkgs/README.md`, "`overrideAttrs` and `overridePythonAttrs`"):
  - Use the main version of the dependency if at all possible.
  - Need another version: factor out a function that builds multiple versions, including the main one.
  - Need an option: add an explicit argument to the package and use `override`.
  - Need a patch in a dependency: ask its maintainers whether it can go into the main version.
- `strictDeps = true` and `__structuredAttrs = true`: nixpkgs-vet fails new top-level packages
  that don't evaluate with both (NPV-164 to 167, v0.3.x). Don't write what the builder already
  sets: `buildRustPackage` and `buildPythonPackage` set `strictDeps`, and a reviewer flagged the
  redundant line on #571722. Check with `nix-instantiate --eval -E 'with import ./. {}; { inherit
  (<attr>) strictDeps __structuredAttrs; }'`.
- GPU backends follow `config.cudaSupport` / `config.rocmSupport`. Don't add `-cuda`/`-rocm`/
  `-vulkan` variant packages or `*Support` arguments that only pass flags on to a dependency: take
  the dependency as it is, and document the `override` for other backends (Vulkan). This is what
  the CUDA team asked for on #571722; one build carries one backend.
- A package whose version must not be bumped on its own gets a `# nixpkgs-update: no auto update`
  comment; update it from the script of the package that pins it.
- Build with the default `stdenv` compiler. A build error from a newer GCC (a missing `#include`,
  a stricter warning) gets a patch with the upstream issue or PR linked, not `gcc14Stdenv` or
  `overrideCC`. Only about 15 packages pin an older GCC, mostly unmaintained code (procmail,
  cuneiform); the others document why and when the pin can go (`libpqxx`: "solved when 8.x is
  released"); old GCCs get removed (gcc9/gcc10 in 2025), which breaks their pins. CUDA's
  `backendStdenv` picks its own GCC for nvcc (GCC 14 with CUDA 12.9), so a CUDA build can fail
  where the CPU build passes, and the other way round: build every backend.
- Don't run prebuilt tools during the build either: e.g. replace `protoc-bin-vendored` with
  nixpkgs' `protobuf` (`PROTOC`), as `gitlab` does. Vendored Rust crates live under `$cargoDepsCopy`.
- `meta` last:
  - `description`: one capitalised sentence, no leading article, doesn't name the package, no trailing punctuation.
  - `license`: `lib.licenses.<id>` matching upstream (`unfree` if none).
  - `maintainers`: set for new packages, e.g. `[ lib.maintainers.<handle> ]`.
  - `mainProgram`: hardcoded string, only if one main executable exists.
  - `platforms`: set. `sourceProvenance`: set if not built from source.
- Add `passthru.updateScript = nix-update-script { };` where it works; link `passthru.tests` / `nixosTests`.
- **Tests in `passthru.tests`**: use standard `runCommand`, NOT `testers.runCommand`. `testers.runCommand` is a fixed-output derivation with network access (designed to invalidate fetchers); hermetic package tests in nixpkgs must run offline.
- **Package only what upstream ships**: do not handwrite shell completions in `postInstall` (`cat <<'EOF' > ...`); install completions, man pages and desktop files only when upstream provides them in `src` or generates them (`--generate-completion`).
- **Minimal derivation interfaces**: do not invent bespoke package arguments (`databaseDrivers`, `features`) unless actively required by in-tree callers; use standard `tags` or `buildFeatures` lists.

## 3. Pre-push gate
1. **Mechanical gate**: run `nix-check-nixpkgs-pr --pr-body <body-file> --drvs-against <last pushed head>` (kleinbem/nix-toolbox, on `PATH` in the workspace shell). Before the first push there is no pushed head: leave `--drvs-against` out (it only reports whether tests must rerun, and nothing was tested yet).
   It executes the full mechanical verification in one pass:
   - `nixfmt --check` on changed `.nix` files;
   - `./ci/nixpkgs-vet.sh` structural check against the base revision;
   - `nix-check-workarounds` links audit;
   - derivation rules (`meta.position`, `deadnix`, `statix`, no `testers.runCommand`, no inline shell completions, `doCheck = false` reasons);
   - PR body template preservation, AI policy checkbox, and disclosure verification.
   **Never push or open a PR until this gate exits 0 with `✅ no failures`.**
2. `nix-build -A <attr>` (sandbox enabled)
3. Run the binaries in `./result/bin` with a meaningful invocation (not just `--help`).
4. `nix-build -A <attr>.tests` for package test suites (selecting nested tests individually where needed) and any relevant `nixosTests.<name>`
5. **Empirical measurements**: If a change modifies dependencies or tags, measure exact unrounded closure byte sizes with `nix path-info -S <new> <old>` (and `-Sh` for summary) and binary size deltas. Never guess or round numbers in the PR body.
6. `nixpkgs-review wip` (pre-commit) or `nixpkgs-review pr <N>` (after push) to build dependents.
   In a shallow clone, nixpkgs-review's fetch of the base fails ("unrelated histories"): create a
   local base branch and pass `--remote file://<clone> --branch <base>`.
   When dispatching multi-platform CI (`nixpkgs-review-gha`):
   - Include test derivations in the build matrix (e.g. `<attr>`, `<attr>.tests.<name>`).
   - Separate NixOS VM tests from the multi-platform matrix: run VM tests on a KVM-capable Linux builder, as fleet ARM runners lack KVM and fail on VM tests.
   - Target active platforms for the target branch (`x86_64-linux`, `aarch64-linux`, `aarch64-darwin`). For 26.05 changes specific to `x86_64-darwin`, include that platform; it was dropped in 26.11.
   Keep `post-result=false` (`--print-result`) on draft PRs so noisy WIP tables stay off the thread.
   On ready PRs (and when marking a PR ready or running `nixpkgs-review-gha` on request), use
   `-f post-result=true` by default without needing a separate OK: committers look for the build
   report in the PR thread before merging. Before marking a draft PR ready, verify a
   `nixpkgs-review` comment for the current head is already on the PR (or run `review.yml` with
   `-f post-result=true`).
   A nixpkgs-review-gha run shows "success" even when packages failed to build; judge it with
   `scripts/review-result <run-id>` (per-system built/failed from the report, non-zero exit on
   any failure, `--wait` to block until done), never by the run status.
7. A new NixOS module gets an entry under "New Modules" in
   `nixos/doc/manual/release-notes/rl-<YYMM>.section.md`. A major or breaking package change
   gets a Nixpkgs release note in `doc/release-notes`; a package removal gets a throwing alias
   instead of a note (`CONTRIBUTING.md`, "Release notes"), with the name quoted:
   `foo = throw "'foo' was …"; # added YYYY-MM-DD` (`pkgs/README.md`, 927ea0853, 2026-11-25).
8. Fill in the PR template checkboxes honestly (`.github/PULL_REQUEST_TEMPLATE.md`, including the `[Nixpkgs Release Notes]` / `[NixOS Release Notes]` links).
   Keep the section headings and the template in place (#585559 allows omitting inapplicable checkboxes or adding short change-specific ones, though keeping the standard entries satisfies `nix-check-nixpkgs-pr`). Tick a box only once it is true for the exact commits being pushed, and always include the mandatory automation/AI policy disclosure.

## 4. What reviewers commonly ask for
Recurring themes from committer reviews of comparable PRs (Tauri/Rust apps, services with
modules: #549345, #398998, #265771, #507754, #442904, #302495, #324127, #416148, #287923, #278454).
- **Explain every non-obvious choice in a Nix comment**, including why a test is skipped or
  `doCheck = false` (e.g. "no tests", "skipped in upstream CI too" with a link).
- **Justify closure growth**: If a change increases closure size (e.g. new source drivers, AWS/GCP SDKs), explain the trade-off immediately in the first paragraph of the PR body (upstream release parity, URLs/features enabled) to preempt "closure bloat" objections.
- **Patches:** turn non-trivial inline `substituteInPlace` into patch files. For each hunk ask
  "does it need Nix-specific knowledge?"; if not, it belongs upstream (link the upstream PR).
  The reviewer checklist (`pkgs/README.md`, "Reviewing contributions") requires every patch to
  have a comment with either the upstream URL or the reason it wasn't upstreamed; an upstream
  PR is a plus, not a condition. Patches available remotely are fetched (`fetchpatch`), not vendored.
- **Build FOSS from source**; prebuilt binaries are for unfree software. When compiling from
  source, don't `patchelf` rpaths: `buildInputs` already end up in the rpath.
- `fetchFromGitHub` with `tag = "v${version}"` rather than `rev`; `lib.getExe pkg` rather than
  `${pkg}/bin/pkg`; build tools (`pkg-config`, `cmake`) in `nativeBuildInputs`.
- **Tests:** link `passthru.tests` to `nixosTests`; new-style NixOS tests (no `handleTest`).
- **NixOS modules:**
  - configuration as RFC 42 `settings` (freeform, via `pkgs.formats.*`, with sensible defaults);
  - secrets never in `settings` or the store, only loaded from files (`EnvironmentFile=` or
    systemd credentials);
  - a full systemd hardening set (e.g. generated with `shh`), `systemd.tmpfiles.settings` for dirs.
- **Derivation shape** (from review feedback collected by others): `strictDeps = true` unless
  the builder sets it;
  `finalAttrs` instead of `rec`; `makeBinaryWrapper` when the wrapper needs no shell logic;
  no top-level `with lib;`; keep build-only tools out of the runtime closure; `--set-default`
  rather than `--set` for env vars users may want to override; install shell completions,
  desktop files and icons when upstream ships them.
- **Scan of 299 merged `init at` and `nixos/` PRs (2026-10-19, about 2000 reviewer comments),
  by number of PRs where reviewers raised it.** Most are one-line `suggestion` blocks, so get
  them right before review:
  - `finalAttrs` instead of `rec` (58 PRs), with `tag = "v${finalAttrs.version}"` (28) and
    `changelog = ".../releases/tag/${finalAttrs.src.tag}"`;
  - maintainers (39): one set for every new package, added in its own first commit
    `maintainers: add <handle>`; `maintainers = with lib.maintainers; [ … ]` is fine, `meta = with
    lib;` is not (20, an ongoing removal effort);
  - `meta.description` (34): short, no article, no package name; the rest goes in
    `longDescription`;
  - commits (23): squash fixups, lowercase `<attr>: init at <version>`, PR title matching;
  - `versionCheckHook` (`doInstallCheck = true; nativeInstallCheckInputs = [ versionCheckHook ];`)
    and `passthru.updateScript = nix-update-script { };` are common suggestions (14 PRs each);
  - `doCheck = false` set explicitly with the reason, even though it's the default for some
    builders (#569767);
  - `makeBinaryWrapper` over `makeWrapper`; build-time tools and hooks in `nativeBuildInputs`;
  - build from source instead of downloading a release binary, also for plugins (#546167);
  - usual attribute order: `pname`, `version`, `src`, `nativeBuildInputs`, `buildInputs`, phases,
    `passthru`, `meta` (#383450).
  - Reviewers object to LLM-style text: "LLM comments are usually way too long and verbose"
    (#571214), and some only review PRs whose template checkboxes, incl. the AI policy, are
    filled in (#556686).
- **Seen in December 2026:**
  - attributes that repeat a default get removed: `doCheck = true` for Python packages,
    `sourceProvenance = [ fromSource ]`, `env.CGO_ENABLED = 1` (#520196, #587981, #554077);
  - `cacert` in `nativeCheckInputs` sets `SSL_CERT_FILE` through its setup hook, don't export it in
    `preCheck` (#588717, #587981);
  - Python tests are selected with `disabledTests`, `disabledTestMarks` and `enabledTestPaths`, not
    raw `pytestFlags` (#609242, #604039, #582923);
  - inputs and function arguments the package no longer uses get flagged (#609432, #609806);
  - PRs that read as LLM-generated get closed, sometimes without a review and despite a disclosure
    (#590274, #601292), or after the author's agent kept answering in the thread (#601543).
- **NixOS modules, official checklist** (`nixos/README.md`, "Reviewing contributions"): every
  option has a type, a default, an example and a description; module `meta.maintainers` and
  `meta.doc` set; module tests added to the package's `passthru.tests`; nothing unneeded in
  `environment.systemPackages`; the module works with other modules. Reviewers also ask for
  `environmentFiles` (a list) over a single file and for documented `settings` keys the module
  reads itself, so `cfg.settings.x or default` isn't needed (#519655, #552984).
- **CUDA in NixOS module docs:** never suggest per-package `cudaPackages` overrides (e.g.
  `cudaPackages = pkgs.cudaPackages_12`) — CUDA version must be switched globally via
  `nixpkgs.overlays` (`cudaPackages = final.cudaPackages_12`). Link
  `#cuda-configuring-nixpkgs-for-cuda` in the Nixpkgs manual when mentioning `cudaCapabilities`
  (NixOS/nixpkgs#581183).
- **Process:** read the whole review before pushing, apply every suggestion or answer it, and
  don't make reviewers repeat themselves.

Practical notes:
- Compute or refresh a vendored patch against the source after only the patches that precede it (not raw `src`, and stopping before the target patch itself), and check `substituteInPlace`/`--replace-fail` patterns after `patchPhase`: an earlier patch may have shifted lines, and `patch` applying at a hunk offset writes a `.orig` backup file that `pip`/directory installs copy into `$out` (#587923).
- A test suite that fails fast hides the next failure. Find them all in one pass with a
  `nix-shell -A <attr>` replay of the build and `cargo test --no-fail-fast` (or the equivalent).
- A fresh nixpkgs worktree has its tracked symlinks as plain files (`/etc/gitconfig` sets
  `core.symlinks = false`), and treefmt's editorconfig check fails on them. Restore them
  (a symlink with an uncommitted change is left alone):
  `git ls-files -s | awk '$1==120000{print $4}' | while read f; do git diff --quiet -- "$f" || continue; rm "$f"; git -c core.symlinks=true checkout -- "$f"; done`.
- Before dropping a workaround because "the upstream fix merged", grep the source at the new pin
  for every path that still needs it, or build once without it. A fix covers the path its PR
  names, not every path with the same symptom (#571722: #2492 fixed `serve`, two
  `scan-refresh` tests still needed `cacert`).
- Skip single tests (`checkFlags`), not whole crates or packages: an exclude hides every later
  failure of that crate, and each skip needs a comment with the upstream link. Before carrying a
  skip into an update, check the test can still fail under the build's profile (a timing test
  that asserts only in release is inert with `checkType = "debug"`).
- A hand-pinned `rev` bump: recompute the old pin's hash the same way first
  (`nix-prefetch-url --unpack <archive>` then `nix hash convert --to sri`); if it matches the stored
  hash, the method is right for the new one. Compare the two revs' lockfiles and pins to know
  which other hashes (cargo, pnpm, vendored sources) change.
- Eval isn't verification. Build the narrow derivation that runs the check: the NixOS manual
  for module docs, the package's tests, the VM test.

### PR text
What a PR body needs is the same for every upstream: `upstream-contributing` section 4 ("What a
PR body needs, whoever writes it"). Nixpkgs adds the template (kept as it is, every tick true for
the exact head) and the rule below.

### Who writes it under the current rule
- Upstream policy (#581542, merged 2026-11-15, reverted by #588631 and restored by #588642 the same
  day; #589256 on 2026-11-21 allowed AI feedback on prose; #599952 on 2026-12-16 added issues;
  the new Steering Committee may revisit it): `CONTRIBUTING.md` ("Use of LLM output in prose")
  bans LLM output (including LLM English polishing) in issues, PR descriptions, comments, reviews, and
  commit bodies; machine translation of the author's own text and picked quotes are allowed (#599954,
  which would have banned LLM translation too, was closed unmerged 2026-12-26). Reread that
  section before every PR so Martin has current upstream context. `AGENTS.md` steering for nixpkgs
  was proposed and rejected (niklaskorz strongly opposes it); don't suggest it.
- His disclosure line, reused verbatim with the tools from each PR's `Assisted-by:` trailers:
  "Written with assistance from <tool (model)>; reviewed, understood, and tested, with
  `Assisted-by:` trailers on commits." No "Prepared with", no trailer-shaped `Assisted-by:`
  line without models in the body.
- Agent's part (`upstream-contributing` §0): surface the upstream policy above, default to giving
  facts as notes/keywords/URLs, and help with form or drafts when Martin asks. When Martin provides
  PR/comment text, **accept it as his text without gatekeeping or rejecting it for overlapping with
  session discussion**; only check factual accuracy (versions, links, test results, template
  checkboxes) and post it with his OK by keeping everything from `## Things done` to the last link
  line of the old body. Never rebuild the template: a reformatted one lost its links and gained
  false ticks.
- Since #589256 (2026-11-21) AI feedback on prose is explicitly allowed: "private review (for
  feedback on code or prose writing)" is out of scope "if no substantial amount of their output is
  included". So the cheap path for Martin: he writes a rough version, the agent reviews it (wrong
  facts, unclear or missing points, typos, a word or two), he fixes it. Feedback, not a rewrite.
- When Martin asks for a full draft anyway, give it, and say once that posting it as it is would be
  LLM output under #581542 (such PRs can be closed or hidden). He decides.
- If the rule is relaxed, the section above still decides what the text looks like.

## Building and testing in the kleinbem setup
nixpkgs-review-gha, the review-result script, hardware tests, caches, the nix-packages registry
of open nixpkgs PRs and the holds are described in `nixpkgs-packaging`
(`references/fleet.md`), together with the whole lifecycle of bringing an app into nixpkgs.

## Review checklist
For the review before ready (`upstream-contributing`, section 6):
- Commits: `<attr>: init at …` / `<old> -> <new>` / `nixos/<module>: …`, one per logical unit,
  `maintainers: add` first, `Assisted-by: <tool> (<model + version>)` on each commit the agent
  touched (section 1); PR title matches.
- Base branch fits the rebuild count (section 0).
- Derivation shape (section 2 and the 2026-10-19 scan in section 4): `finalAttrs`, `tag =`,
  `strictDeps`/`__structuredAttrs` (not repeating builder defaults), GPU flags from `config`
  (no variant packages), attribute order, `meta` complete (description style, license,
  maintainers, `mainProgram`, platforms), updateScript, version check.
- Every patch, `substituteInPlace`, skipped test and `doCheck = false` has a comment with the
  upstream link or the reason; patches available remotely are fetched.
- Variants and pinned packages carry `# nixpkgs-update: no auto update`.
- Modules: `nixos/README.md`'s checklist (type, default, example, description per option;
  `meta.maintainers`, `meta.doc`), RFC 42 `settings`, secrets only from files, hardening,
  `passthru.tests` linking the NixOS test, release note, `redirects.json` entries.
- NixOS tests: new style, falsifiable, no `! cmd` no-ops under errexit.
- PR body: template kept, boxes true for the exact head (nixpkgs-review-gha judged by its report,
  not the run status), AI disclosure, short, "I", written by Martin (#581542).

Mechanical consistency checks, run them (don't eyeball) before ready. `nix-check-nixpkgs-pr` in
kleinbem/nix-toolbox does the first four (the option check only notes unlinked `{option}`) (`--log` for warnings, `--drvs-against <rev>` for the
derivation comparison); run it in the PR worktree. Builds and tests don't catch
these; an outside review of #571722 found two after a week of green runs:
- Every variant's `meta.position` points into its own file (`nix-instantiate --eval -A
  <variant>.meta.position`). A bare `.override` keeps the base file's position, so nixpkgs-update
  never sees the variant's opt-out; re-anchor it like `llama-cpp-vulkan` does
  (`overrideAttrs` that re-inherits `meta.description`).
- Each variant file matches its model (`pkgs/by-name/ll/llama-cpp-vulkan/package.nix`); diff the
  variant files against each other.
- Option references in module docs that should link use `[](#opt-…)`: nixos-render-docs renders
  `{option}\`…\`` as plain code without a link (`html.py`); both forms are allowed. Check the
  built manual, not the source, before claiming a link renders.
- Every workaround comment names its upstream PR or the reason (`grep -n -i 'workaround\|fixed
  upstream\|drop with' …`), and the link matches the PR's current state (merged, open).
- Re-check that unchanged derivations stay unchanged after a fix (`nix-instantiate` before and
  after), so you know whether tests must rerun.
- Read the warnings of the green runs, not only the failures: group them (`grep -i warning log |
  sed` away numbers and store hashes `| sort | uniq -c`) and sort them into ours, harmless and
  upstream. Fix ours (e.g. a NixOS test passing `timeout=120` instead of
  `dt.timedelta(...)`, a test-driver deprecation), explain the harmless ones (cmake `unused-cli`
  for options the build never reads), and note upstream ones as a possible PR.
- Judge outside review findings yourself before applying them: severities are often wrong, and a
  suggestion can contradict nixpkgs practice (e.g. marking a wrapper unfree when only its
  dependency is).
