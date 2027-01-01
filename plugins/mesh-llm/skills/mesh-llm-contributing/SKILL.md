---
name: mesh-llm-contributing
description: Use when preparing, updating, or reviewing a pull request to Mesh-LLM/mesh-llm (MeshLLM host, Skippy, native runtimes, packaging scripts) to follow its build, validation, commit, attribution and PR-template rules.
disable-model-invocation: true
---

# Mesh-LLM/mesh-llm Contribution & PR Workflow

Layer 3 of 3: read `upstream-contributing` and `mesh-llm-org` first (from installed plugin paths, or home-manager links at `~/.agents/skills/<name>/SKILL.md`).
This skill holds only what is specific to Mesh-LLM/mesh-llm and wins where they differ.
PR and issue numbers (`#2577`) refer to Mesh-LLM/mesh-llm unless another repository is named:
open them as `https://github.com/Mesh-LLM/mesh-llm/issues/<N>` (GitHub redirects a PR number to the
PR), or with `gh pr view <N> -R Mesh-LLM/mesh-llm` for a PR and `gh issue view <N> -R Mesh-LLM/mesh-llm` for an issue.

Sources of truth in the repo: `AGENTS.md` (root), `mesh/AGENTS.md`, `.github/AGENTS.md` (CI),
`CONTRIBUTING.md`, `.github/PULL_REQUEST_TEMPLATE.md`, `.github/instructions/pr.instructions.md`,
and the repo-local skills in `.agents/skills/` (e.g. `release-notes`, `manage-ci`). Read the ones
for the touched area before acting; the project moves fast (several merges a day; 304 squash
merges from 2026-11-01 to 12-01, 230 from 12-01 to 12-25, 112 from 12-25 to 2027-01-01:
`git log --since=2026-12-01 --first-parent --format=%s origin/main | grep -c '(#[0-9]*)$'`).
Summary as of 2027-01-01 (the clean-build list in section 1: 2026-10-31).

## 0. Before the first edit (do these, in order)
1. Read root `AGENTS.md`, `mesh/AGENTS.md` and `.github/instructions/pr.instructions.md`.
   Skippy (runtime, `llama.cpp` patches, Skippy crates and tests) left this repository on
   2026-11-28 (#3193): changes there go to Mesh-LLM/skippy (`skippy-contributing`). MeshLLM takes
   the Skippy crates by git from Skippy's `main`, with the commit locked in `Cargo.lock` (#3410,
   2026-12-16; `scripts/skippy-pin.sh` prints repository, commit and version); don't add Skippy
   source, patches or tests here. MoA lives in Mesh-LLM/moa-plugin since #3355.
2. Search open/closed issues and PRs for the problem (`gh search issues|prs --repo Mesh-LLM/mesh-llm`).
3. Check open PRs that touch the same files (`gh pr view <N> --json files`): the project merges
   several PRs a day and reshapes whole areas at once (#3193 removed Skippy and `tools/xtask`).
4. Branch from current `main`; packaged releases (e.g. in nixpkgs) lag behind, and paths move
   (e.g. `scripts/` → `skippy/scripts/`, then out to Mesh-LLM/skippy). The PR branch lives in
   Mesh-LLM/mesh-llm itself as `kleinbem/<topic>`, not on the fork: Martin has write access
   (section 5), so CI runs and can be rerun without a maintainer.
5. Read the design docs for the area (`mesh/docs/design/`: crate ownership, testing, message
   protocol) and the notes in `references/` (e.g. `references/config-lifecycle.md` for anything
   in `MeshConfig`). Trace where a value you add goes (load, snapshot, apply, save) before
   designing: #2446 put an env override into a field that an owner's config apply would have
   written to `config.toml`.

Keep the change minimal: every new flag or option is an interface upstream has to maintain. Leave
to the downstream what it can do robustly itself (an `rm`, a `jq` line); propose upstream only what
replaces fragile patching.

Verify the downstream premise before designing an upstream change: inspect the built artifact
(manifest, `patchelf --print-needed`, bundle layout) instead of reasoning from the package
expression. A planned CUDA toolkit change was dropped once the bundle showed the backend library
lives outside it.
For what a package depends on (products, runtime discovery, network calls, paths), start from
upstream's own packaging page (`mesh/docs-site/content/reference/packaging.mdx`, ours, #3391) and
"Distribution builds" in root `AGENTS.md`, then `references/packaging.md`; it says which facts are
still unverified.

## 1. Designing the change: follow the repository's patterns
Before designing, find the closest existing feature and mirror its shape: grep for an analogous
setting, flag or type, and read the commit that introduced it (`git log -S '<symbol>'`); its file
list is the checklist of touchpoints. Read the comments next to lists, tripwires and registries you extend:
they often say what else has to change with them. Maintainers review against these patterns (from reviews on
merged PRs; numbers are examples):
- **Settings:** a user-facing option is a config setting in `mesh-llm-config`, not only an
  environment variable (#2446: an env-only opt-out was sent back for a TOML setting with the
  variable as override). Template: `analytics.enabled` (#1993). Touchpoints: the field in
  `MeshConfig` and `RawMeshConfig` (a small type in its own `model/` module), the schema
  declaration (`built_in_schema/declarations.rs`, `setting_schema.rs`), its presentation, the
  wiring manifest, `mesh/docs-site/content/configuration/config-reference.mdx` (canonical and checked by the
  docs parity tests; moved from `mesh/website/` in #3238) and `mesh/docs/CONFIGURATION_PR8_CLOSEOUT_AUDIT.md`; struct literals of
  `MeshConfig` in tests need the new field.
  - An environment variable only overrides a setting: apply it in
    `env_overrides.rs::apply_env_overrides` and add it to `CONFIG_OVERRIDE_ENV_NAMES` (two
    tripwire tests pin that list); don't read a `MESH_LLM_*` override with `std::env::var`
    elsewhere. An invalid value is a hard error, never a silent default. Each override also gets
    a test through host-runtime's production `load_config` wrapper (`plugin/config/tests.rs`
    asks for it in the comment above its tripwire). Keep the override out of the persisted field
    (a `#[serde(skip)]` field the getter prefers), or a config apply saves it
    (`references/config-lifecycle.md`).
  - Schema metadata (apply mode, restart scope) and the docs row match what the host really does
    (#2142); reject invalid values in typed validation instead of clamping them (#2113); add a
    save/reload round-trip test, plus the protocol conversion if the setting syncs (#2133).
  - Prefer a default-off setting over removing a capability users may rely on (#2307).
- **File size:** when touching a file over 1,000 lines, put a separable new responsibility into
  its own module (root `AGENTS.md`, "1k LoC refactoring rule"; #2300 asked to move a type out of a
  1,681-line file); never let a file pass 2,000 lines. Reviewers (and CodeRabbit) also object to
  a few added lines of new logic in a file already over 2,000 lines (`run_auto.rs`, #2446): put
  the logic in a small module named for it and leave one call in the big file.
- **Persisted state:** write atomically (temporary file, rename, directory sync) and treat only
  `NotFound` as "no record"; other read errors must not reset state (#2057, #2102, #2142).
  Replacing a user's file keeps its access: its mode on Unix, and on Windows its DACL, which a
  temporary file renamed over it doesn't carry (it inherits the directory's ACL); set and verify
  it through the temporary file's handle before writing, or leave the file alone (#2684).
  Append-only file sinks (`mesh-llm-events/src/audit.rs`, capture logs) open with
  `O_NOFOLLOW | O_NONBLOCK` on Unix and `FILE_FLAG_OPEN_REPARSE_POINT` on Windows, check
  `is_file()` and owner-only permissions (`mode() & 0o077 == 0` on Unix) on the opened handle
  (since `mode(0o600)` applies only on creation), hold an OS lock (`File::lock()`) across length
  measurement, write, and `set_len` rollback, and document private-directory and Windows DACL
  inheritance requirements (#3298).
- **Protocol and wire changes:** keep them additive (new fields, subprotocol feature strings),
  test a mixed mesh with an older release, and say whether a protocol version bump is needed
  (#2285, #2299, #2316). Reviewers trace what an older peer or release candidate does with the
  new value and block on a rolling-upgrade break (#3265: model IDs an older peer doesn't know;
  #3275: the 0.81.0 candidates reject evidence over 1,024 bytes, so the receive limit rose first
  and the larger publish waits for a release, #3684).
- **Plugin API** (`mesh/AGENTS.md`, #3369, 2026-12-12): the plugin-facing surface is public API.
  Additive by default; a new host feature needs a named host capability and is gated on it; never
  bump `PROTOCOL_VERSION` for an additive change; deprecate before removing. The PR gets a
  `## Plugin API` section saying additive or breaking and what an older plugin and an older host
  see. Run `cargo test -p mesh-llm-plugin -p mesh-llm-plugin-manager` and
  `cargo test -p mesh-llm-host-runtime --lib`, and update `mesh/docs/plugins/README.md`, the crate
  README and `mesh/docs-site/content/plugins/`.
- **Every route** (ndizazzo, #3265, #3414, #3447, #3474): a request feature covers HTTP ingress,
  Responses over WebSocket, the native SDK calls and plugin endpoints, with their admission hooks
  and observers; list them in Fix.
- **Reuse:** don't copy a Skippy rule or serializer, or an existing helper, into the host; share it
  (#3310, #3414, #3447, #3478, #3480). No public API that only tests use (#3444, #3502, #3514,
  #3528, #3595).
- **Native patches and the Skippy ABI** now live in Mesh-LLM/skippy (`skippy-contributing`). A
  Mesh change that needs a Skippy change: build against it locally with
  `scripts/skippy-source.sh <checkout>` or `--ref pull/<N>` (it writes the uncommitted
  `.cargo/skippy-local.toml` and rewrites `Cargo.lock`; commit neither, `--pinned` restores the
  lock), and test it in the PR with a `Skippy-Ref:` line (section 5); the Mesh PR merges only after
  the Skippy change is on Skippy's `main` and `Cargo.lock` moves to it (#3224, #3410).
- **Tests:** an extracted test file keeps its env-mutation audit registration (#2291); tests
  pass in the bare Linux lane without extra environment (#2364); every PR of a stack is green at
  its own merge point (#2359, #2374). A gate (a setting that turns something off) needs a test
  that the gated work really doesn't happen, not only that the value parses: pass the request
  in as a closure so the test can make it panic (#2446). A child test helper invoked via
  `current_exe()` is marked `#[ignore = "..."]` and selected by the parent with
  `--ignored --exact` and explicit temp paths, never gated only by an inherited env flag (#3298).
- **Clean build environments** (as of 2026-10-31): distributions run the whole suite in a clean
  environment with only the declared build dependencies, often on busy machines. Check every new
  or changed test against these; each came up as its own PR or issue (several still open):
  - no network and no CA bundle: a client for local endpoints trusts no roots
    (`network::local_http::local_http_client`, #2492). Still open on main (2026-10-31 sandbox run):
    141 tests need a bundle only to build their client, among them the analytics tests
    `queued_events_are_delivered_as_a_batch_on_shutdown` and
    `delivered_events_carry_the_privacy_properties_and_no_free_text`; themed PRs planned
    (skippy-hf-hub first);
  - only declared tools, no fixed paths: `/bin/bash` (#2604), `/usr/bin/true` (#2699), `sysctl`
    (#2672), `ps` (#2673);
  - no usable `HOME`: state only in the test's temp dirs (known open violation, not fixed
    upstream: the SDK lifecycle tests write the real `~/.mesh-llm`);
  - a foreign environment: the builder's `MESH_LLM_*` (#2630/#2707), no terminal (#2605); set them
    with `Command::env` or remove them with `Command::env_remove` on the child, otherwise follow
    the env-mutation contract;
  - slow machines: the result must not depend on machine speed: wait for the event or state
    rather than sleeping, generous bounds, retry only transient failures like ETXTBSY
    (#2700/#2705, #2670/#2696, #2723 fixed by #2704, #2716/#2720);
  - the build options packagers use, e.g. the dynamic native runtime (#2629) and
    `MESH_LLM_BUILD_NO_RUNTIME_DOWNLOAD=1` (#3390): assume neither default of the runtime download;
  - startup must not read its own executable in full (debug test binaries are ~2 GB; #2751).
  A test that really needs network or hardware is `#[ignore]`d with the reason. The product side
  is in `references/packaging.md`. Upstream's `AGENTS.md` and skills state rules without PR
  numbers; keep the numbers for PR bodies.
- **When a maintainer fixes the same thing differently**, close the own PR and the issue with a
  short comment linking theirs, rather than rebasing on top (#2725 after i386's #2704). Verify
  first where the failure reproduces (the Orin for timing flakes; GitHub runners often don't).
- **Stack:** test threads have 2 MiB. Since #3193 every `Test` row runs `cargo test --workspace`
  on the pinned Rust (section 2) with no `RUST_MIN_STACK` (before, the Linux job set 8 MiB, and a plain
  `cargo test` on 1.98.1 overflowed `peer-ingress-2m` in `mesh-llm-host-runtime` where upstream
  didn't: a false #3074, closed). Match upstream's environment before filing. Don't propose raising the limit (or `opt-level` tricks as the
  fix); shrink the frame that grew (#1976 boxed route futures, #2690 split the CLI into
  flattened `Args` groups). Measure before and after (section 2).
- **CLI types (`mesh-llm-cli`):** clap derive defines every option of a struct in one function,
  and debug frames add up (clap-rs/clap#5134), so big option sets go into `#[derive(Args)]`
  structs (`Cli`'s groups in `parser/top_level_options.rs`, #2690). `#[command(flatten)]` keeps
  the `--help` order only when a group is a contiguous run of the old fields, flattened where the
  run was. Re-export new public types at the crate root next to `Cli` (`lib.rs`). Flatten empties
  the parent's implicit `ArgGroup`; nothing uses group ids today.
- **Docs follow the code:** doc comments that state a contract, README examples and the API
  reference for new API objects change with it (#2291, #2300); a UI change needs a screenshot and
  documented behaviour (#2315). The same option is often described in several places
  (`mesh/docs/CLI.md`, `reference/cli.mdx`, `config-reference.mdx`): change them all (#3265,
  #3306, #3414, #3543). A doc comment that explains a mechanism must match what the code
  really does (#2690's review: clap_derive defines fields in declaration order, so "returns
  before the subcommands are defined" was false for most groups).
- **SDK parity** (`AGENTS.md`, since #2703): a public SDK API change is complete only when the
  native bridge, Rust, Node.js, Python, Swift and Kotlin, their tests, product docs and the website
  examples under `mesh/docs-site/content/` change together. Python is back in this repository
  under `mesh/sdk/python` (2026-11-14, `feat(mesh): move Python SDK into the main repository`),
  so no companion PR any more; `ci.yml` checks only its API names
  (`mesh/scripts/check-sdk-contract.sh`, in `just lint` since #3265), not its tests, so run
  `"$SDK_PYTHON" -I -B mesh/sdk/python/tests/test_client.py` yourself. Never hand-edit generated bindings.
- **Claims:** title and body claim no more than the code does (#2298: "phase 1" instead of
  enforcement; #2377: "one body claim is false"). Reviewers reproduce stated test counts at the
  head commit, so give exact commands and counts.

## 2. Building and validating
- Build with `just` only: bare `just` (`just build`) builds the Skippy runtime from source at the
  commit in `Cargo.lock` into `target/debug/native-runtimes` (it downloads one only when that
  commit is a published Skippy release; `MESH_LLM_RUNTIME_FROM_SOURCE=1` forces the source build),
  then the host and console; `just mesh` the
  host alone, `just build-dev` faster. `cargo build/check` alone is not a complete product build.
- **Synthetic runtime** (#3458, 2026-12-20; root `AGENTS.md`): for routing, gossip, VRAM math,
  streaming, tool calls and error handling, `just build-sim` builds a debug host that serves
  `sim://…` models without weights, `just test-sim` runs its tests, and
  `just sim-cluster --preset hetero-2node --hold` starts an isolated mesh. `MESH_LLM_SIM_HARDWARE`
  picks a virtual machine (e.g. `8gb-rtx4060`), `POST /api/sim/fault` injects failures. It never
  goes into default or release builds; editing it, run Clippy with and without
  `--features synthetic-runtime`. For plugins, hooks and live proxies `mesh-dev` (below) stays.
- Run Cargo commands one at a time (lock conflicts otherwise).
- Validate by changed surface (root `AGENTS.md`, "Minimum validation by change type"):
  - **Rust:** `cargo check -p <crate>`, `cargo test -p <crate> --lib` while iterating and the full
    `cargo test -p <crate>` for changed crates and their dependents before the PR (`--lib` skips
    the integration and doc tests CI runs),
    `cargo clippy -p <crate> --all-targets -- -D warnings`, and `just lint` (what CI's Lint job
    runs: `cargo fmt --all -- --check`, workspace Clippy with Cargo's own warnings denied (#3412),
    the Node SDK client checks and tests (Node.js and npm, #3265), ShellCheck and the script
    tests). Code
    reachable from the `mesh-llm` binary also needs
    `cargo check -p mesh-llm` and `cargo clippy -p mesh-llm --all-targets -- -D warnings`.
    Format with `cargo fmt -p <crate> -- <file>` (never `cargo fmt --all -- <file>`: it loses the
    crate's edition) and run `cargo fmt --all --check` before committing.
  - **Automation** (since #3193): `tools/xtask`, `cargo xtool`/`cargo xtask`, the `ci/` directory
    and the lane planner are gone; don't call or restore them. Automation is plain `just` recipes
    and scripts under `scripts/`, tests under `scripts/tests/` wired into `just lint`; logic goes
    in a script that runs locally, not in workflow YAML. The Python ban and its `ci-crate-lists`
    check went with xtask (CI itself now has `scripts/ci-cpu-host-smoke.py`).
  - **Shell-only:** a syntax check (`bash -n`) plus the nearest test under `scripts/tests/`.
  - **CI:** read `.github/AGENTS.md` and `.agents/skills/manage-ci/SKILL.md` (both short), then run
    `actionlint` and `just lint`; update `references/current-inventory.md` with any workflow change.
- Script tests call `/bin/bash` and `/usr/bin/true`. On NixOS, run a local copy with the paths
  substituted (`type -P bash`, `type -P true`; `command -v true` returns the shell builtin;
  upstream issues `#2604` and `#2699`), and
  compare against unmodified `main` to separate host failures from your own (e.g. some CUDA
  toolkit tests error on hosts without the toolkit, with or without a change).
- Local toolchain (NixOS, kleinbem fleet): no Cargo on `PATH`, so use
  `nix shell nixpkgs#cargo nixpkgs#rustc nixpkgs#clippy nixpkgs#rustfmt nixpkgs#gcc` (add
  `nixpkgs#protobuf nixpkgs#cmake nixpkgs#pkg-config` for `mesh-llm`). `.cargo/config.toml` routes
  rustc through `sccache`; without it, run with `CARGO_BUILD_RUSTC_WRAPPER=` (empty). `just`
  recipes still require `sccache` on `PATH` (`with-lld` checks it), so add `nixpkgs#sccache
  nixpkgs#lld`, `nixpkgs#nodejs nixpkgs#pnpm` for `just mesh` (console UI) and
  `nixpkgs#shellcheck nixpkgs#nodejs` for `just lint`. "mold is
  unavailable" linker-probe warnings are harmless. Since #3413 (2026-12-29) `rust-toolchain.toml`
  pins Rust `1.100.1` and CI installs the same version; rustup follows the file, `nixpkgs#rustc`
  does not. A green local `cargo clippy` on another version does not guarantee `Lint` is green
  (CI's then floating stable `1.101` broke `Mesh-LLM/mesh-llm#3490` with stricter Clippy rules).
- Code rules for new code: no new warnings or `#[allow]`; functions under the Clippy line and
  cognitive-complexity limits; the file-size rule from section 1; no generic `utils`/`common`
  modules.
- Run locally what the PR's CI runs (`ci.yml`, since #3193; `just test-all` = `just lint`,
  `just test-rust`, `just test-ui`), so the PR doesn't fail on something cheap:
  - `mesh-llm-cli` parser files changed: `just cli-inventory-check` (needs npm);
  - `just test-sdk-task-routing` (#3388): the host-runtime task tests without the default ONNX
    feature, which the Linux `Test` row runs after the workspace suite;
  - the Linux smoke needs a runtime and a GGUF: `scripts/ci-skippy-runtime.sh .deps/skippy <sha>
    skippy-runtime` builds the runtime (`scripts/fetch-skippy-runtime.sh <dir> cpu` works only when
    the pinned commit is a Skippy release), then
    `just smoke <dir> <model.gguf>` and `just test-with-runtime <dir>` (Unix only).
  The env-mutation census, `cargo machete` and `ci-crate-lists` were xtask/Quality checks and no
  longer run.
- Docs: internal docs live in `mesh/docs/`; the public site is one Nextra site in
  `mesh/docs-site/` (#3238, 2026-12-01) with its MDX docs under `content/`; never edit the
  generated `out/`.
  Some tests read docs (`include_str!`, e.g. `mesh/docs/CLI.md` in the host-runtime plugin config
  tests): grep for the touched file and run those tests.
- Tests for a fix must fail on the old code: run them once against the code before the fix. Don't
  change process-wide state such as `PATH` inside a test (tests run in parallel, and `set_var` is
  `unsafe` in Rust 2024); re-run the test binary as a child with `--exact <test>` and the
  environment set on the child.
- **Timing tests** (#2670, #2696): hold a slow callback on a `CallbackGate` (`test_support.rs`)
  instead of sleeping and checking milliseconds. A deadline the worker must reach the plugin
  within needs room for a busy machine (500 ms there), and a wait whose result comes from the
  callback gets a generous bound (10 s): neither slows a passing test. Declare a gate's release
  guard after the `Arc` of the driver, or a failing assertion aborts the binary through the gate's
  timeout instead of failing cleanly. Fixing one flaky test, sweep the file for the same pattern
  and run the whole suite repeatedly under load (`timeout 120 sh -c 'while :; do :; done' &` times
  4 × cores): CI found a fifth test the issue hadn't named. Before raising a bound, check the
  fixture's own waits: a fake server that holds its connection 5 s ends the probe by EOF, so a
  shutdown bound above that would pass even with the cancel broken.
- A proof probe must break every place that enforces the property: the proposal deadline is held
  both in `propose`'s reply wait and in the passive fence, and a probe that broke only one let a
  test pass (#2696).
- Claims about runtime behaviour need a built binary, not only reading the code. Grep for every
  caller of what you gate (the startup update check had a second caller in the console API). To
  check outgoing requests, run it behind a logging `HTTPS_PROXY` (reqwest honours it) and compare
  with and without the change.
- **Live proxy, routing, timeout, hook and plugin repros:** use `kleinbem/mesh-dev-plugin`
  (`mesh-dev`, also packaged in `kleinbem/nix-packages` and runnable via `mesh-dev test-suite`)
  instead of real GGUFs or hand-rolled mock HTTP servers. It provides deterministic zero-GPU
  `dev/*` models (`dev/echo`, `dev/slow-ttft-{15,45,75}s`, `dev/slow-sse-1tps`,
  `dev/mid-stream-drop`, `dev/http-{429,503}`, `dev/malformed-sse`, `dev/tool-call-edge`,
  `dev/mem-probe[-hold-5s]`, `dev/env-probe`, `dev/virtual-echo`), fault injection ops
  (`inject_health`, `inject_crash`, `inject_http_fault`, `set_model_override`), a bounded
  HTTP/observation/exchange inspector, and 5 declarative live E2E suites covering the full v3
  plugin contract (MCP, stapled HTTP, hooks, backpressure, security boundaries). Every upstream
  `Mesh-LLM/mesh-llm` issue or PR uncovered or reproduced with `mesh-dev` must be pinned
  immediately in `kleinbem/mesh-dev-plugin` (`docs/CAPABILITY_AUDIT.md` plus matching
  `suites/*.toml` / `tests/*.rs`) and in any downstream `WORKAROUND` (e.g. `kleinbem/nix-packages`)
  using `upstream: Mesh-LLM/mesh-llm#N` or `tracking: Mesh-LLM/mesh-llm#N`.
- When a change replaces a mechanism (a command → a system call), grep for comments, doc comments,
  docs and error messages that describe the old one (a maintainer had to fix `parse_hostname`'s doc
  on #2444). Also compare the old mechanism's behaviour in edge cases: `ps -o comm=` kept the name
  from exec time, `proc_pidpath` follows a renamed or deleted file (#2673); an in-place write kept
  the file's Windows DACL, a renamed temporary file doesn't (#2684). For a mechanical rename of fields, drive the rewrite from rustc's E0609 spans
  (`cargo check --message-format json`), then grep docs and design docs for the old names
  (#2690 missed `mesh/docs/design/VIRTUAL_LLM.md`).
- A CLI refactor that should not change the surface: compare against main with
  `cargo run -p mesh-llm-cli --bin mesh-llm-cli-inventory -- --check <main's inventory.json>` and
  a throwaway test that dumps `render_help`/`render_long_help` of every command, all options
  unhidden; both byte-identical (#2690).
- Stack use: a throwaway test that re-runs the overflowing test as a child on a thread of a given
  size (binary search, 16 KiB steps; dispatch it with `packages=`/`filter=` on all three
  platforms). Frame sizes: `objdump -d -C` of the debug test binary; frames over a page allocate
  through a probe loop (`sub $N,%r11`), so add that to the final `sub $M,%rsp`, or every large
  frame reads as 4 KiB.
- Pre-flight check on GitHub's runners instead of the workstation, before opening the PR and
  before every push to its branch (so upstream's CI isn't spent on a failing head): push the head
  to a `preflight-*` branch on the fork and run upstream's own commands there.
  `check.yml` in kleinbem/mesh-llm-ci mirrors `ci.yml`'s lanes (kleinbem/mesh-llm-ci#32,
  2026-12-11) with the checkout's own setup action and `just` recipes:
  `gh workflow run check.yml -R kleinbem/mesh-llm-ci -f ref=<full sha>` (`-f lanes=rust` for Lint
  and Test only, `-f packages='…'`/`-f filter=…` to narrow the Test rows). It doesn't mirror a
  `Skippy-Ref:` override, the `PR / …` gates, `just test-sdk-task-routing`, the Node.js 24.20.0
  setup of `Lint` and the Windows `Test` row, or that row's extra tests (installer tray and
  rollback, Skippy build retry, chat script, split diagnostics, Node SDK paths; checked
  2027-01-01); its Resolve summary lists `ci.yml`'s jobs, so a
  new upstream lane shows up there. `run.yml` stays for one-off scripts on one platform. A 503 "Egress is over the account limit" from sccache is GitHub's cache
  service, not the change: rerun the failed job later. Take the full SHA from git or the API
  (`gh pr view <N> --json headRefOid`), never type or complete it. CI runs the pinned Rust
  `1.100.1` on every row (`rust-toolchain.toml` and `.github/actions/setup`, #3413); match it. If
  the local `nixpkgs#rustc` is another version, run `check.yml -f lanes=rust` before opening or
  updating the PR.
  What stays local: behaviour of a built binary and distribution-specific tests.
  Upstream lints Clippy on Linux only (`Lint` job), and main carried 44 Windows findings
  (2026-11-09, mostly the now-removed `tools/xtask` and tests; none on macOS). For a change to code
  that compiles on Windows, also run
  `gh workflow run clippy-diff.yml -R kleinbem/mesh-llm-ci -f repo=kleinbem/mesh-llm
  -f base=<merge-base SHA> -f head=<head SHA> -f platform=windows -f packages='<changed crates, space-separated>'
  -f features=mesh-llm-system/dynamic-native-runtime,mesh-llm-skippy-adapter/dynamic-native-runtime
  -f toolchain=<the version in rust-toolchain.toml>`: it fails only on findings the change adds (#2969: base 1, head 1, 0 new).
  Pass each feature only when its crate is selected or a selected package names it as a direct
  dependency (Cargo's rule). macOS code that spawns `ps` or `sysctl` passes on
  runners and fails in the Nix darwin sandbox; prefer `libc` calls. For a process's identity use
  what the kernel recorded at exec (`proc_pidinfo` `PROC_PIDT_SHORTBSDINFO` `pbsi_comm`, any
  account; `sysctl` `KERN_PROCARGS2`'s exec path, same account), not `proc_pidpath`, which
  follows the file: a renamed executable reports the new name, a deleted one `ENOENT` (#2673).
  Tests that hardcode `/bin/bash` or `/usr/bin/true`: on NixOS run them under
  `bwrap --dev-bind / / --ro-bind <dir with bash,sh> /bin --ro-bind <dir with true,env> /usr/bin`
  (envfs doesn't satisfy it). The reverse also holds: envfs serves `/usr/bin/<tool>` from `PATH`,
  so a hardcoded path that fails in the Nix sandbox passes on the workstation; reproduce with
  `bwrap --dev-bind / / --tmpfs /usr/bin -- <test binary> <filter>`.
- Pre-flight details (kleinbem/mesh-llm-ci, local clone `~/Develop/github.com/kleinbem/mesh-llm-ci`):
  - A newer queued run cancels the waiting one (concurrency group).
  - `clippy-diff.yml` takes `packages=` space-separated and rejects a comma list at "Validate
    inputs" (#3134).
  - To prove a test fails without the fix, push a no-fix branch and run the same command on it.
  - jj: pushing the working-copy commit to a `preflight-…` branch makes it immutable, and jj
    quietly starts a new empty `@`. Keep an empty `@` on top (`jj new <change>`) before pushing,
    rebase by change id (`jj rebase -r <change> -d main@origin`, `--ignore-immutable` once
    pushed), never `-r @`, and check the head's description before pushing the PR branch
    (#2528: an empty head failed the then-required commit-convention check).
  - Rebase a PR of several commits from its first one (`jj rebase -s <first change> -d
    main@origin`); `-s <bookmark>` moves only the commits from the bookmark on and leaves a
    conflict that deletes the file the first commit added (#2684).
- Platforms: code under `cfg(unix)` also runs on macOS, and `cfg(not(unix))` on Windows. If a
  platform keeps the old path, say so in the PR with the reason and the equivalent (on #2444 a
  maintainer added the Windows variant himself).
- When running Mesh-LLM's code in other CI, replicate upstream's platform rows first (runner
  images, the repository's own `.github/actions`, features per platform, Rust version; read a
  recent successful `main` run's job steps), then simplify only what is proven equivalent:
  `dynamic-native-runtime` everywhere once broke two Linux tests that expected the static runtime,
  and a newer Rust failed Clippy on a deprecation upstream's didn't have.

## 3. Commits
- Clear, user-focused subjects. Since 2026-11 (AGENTS.md) Conventional Commit prefixes are
  "optional hints for release-note classification, not a hook or CI requirement"; the
  `conventional-commits` check and hook are gone. Many maintainer titles are now plain sentences
  (#3355, #3329); ours keep `feat`/`fix`/`test`/…, since an unprefixed title lands under "Other
  changes".
- **Attribution:** upstream no longer polices it. #3109 (2026-11-16) removed the agent/bot/relay
  blacklist, the hook and its Quality check "at the maintainer's request"; `CONTRIBUTING.md`: "CI
  does not police titles or attribution identities", and agent co-author trailers now land on main
  (#3181 `Claude … <noreply@anthropic.com>`, #3156 `sisyphus-dev-ai`). Our own default is still
  no agent trailers in commits until the switch in `upstream-contributing` says otherwise.
- No DCO sign-off is required.
- Squash-merged: the **PR title** becomes the commit subject, and the squashed body carries the
  PR body, so keep agent footers out of it as well (same default).

## 4. Pull request
- Title: conventional and user-focused (the visible change or fix, not the implementation).
- Description (root `AGENTS.md`): start with what the user can now do; CLI or script-flag changes
  show an example command and representative output. The template's **Original problem** comes
  first, so say what the user can now do in its first sentences or in **Fix**.
- Body follows `.github/PULL_REQUEST_TEMPLATE.md`:
  - **Title** and **Original problem**;
  - **Diagnostics:** commands, logs, hardware. Reproduce through the code path that actually runs
    the logic (e.g. `mesh-llm runtime list` doesn't apply runtime compatibility checks,
    `runtime install` does), and find the PR that introduced the behaviour;
  - **Fix**, including compatibility/protocol impact. For changes driven by a distribution, say
    separately what improves for mesh-llm itself and what for the distribution, claim only what was
    verified, and cite established precedent where it exists;
  - **Validation:** checkboxes ticked only for what was actually run; leave a box unticked and say
    why rather than stretch it.
- Optional sections: `## Architecture` / `## Protocol` / `## Plugin API` (section 1) for those
  impacts; CLI changes show example
  commands and output; UI changes need a screenshot.
- AI assistance can be stated in the PR text. Keep it out of commit trailers (see above).
- After opening, don't retitle the PR or rewrite its description for later updates; summarise
  non-obvious follow-up work in comments (`.github/instructions/pr.instructions.md`). A body
  sentence that a later fix made false is the exception: correct that sentence (with Martin's OK),
  so the body never claims what the code no longer does (#2673, #2684).
- **Right before opening, check (all of them, every PR):**
  - main hasn't moved since the last rebase (`gh api repos/Mesh-LLM/mesh-llm/commits/main`);
  - no open PR touches the same files (`gh pr view <N> --json files` over the open PRs); if one
    does, compare the hunks and mention a real overlap in the body;
  - Diagnostics names the PR that introduced the behaviour (`git log -S '<symbol>'` on main;
    follow moves back to the original PR, e.g. #2494: #452 introduced it, #1082 moved it). For a
    test, search its name: a test "from the Skippy split (#2099)" came with #1718;
  - the pre-flight ran on the exact head commit, also after a message-only amend (an identical
    tree can be shown with `git rev-parse <old>^{tree} <new>^{tree}`, but run it anyway);
  - the layered Rust gates from `upstream-contributing` section 3 ran on the touched crates
    (`rust-review`, `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps`, `clippy::pedantic` plus
    `unwrap_used`/`undocumented_unsafe_blocks`/`redundant_clone`, `cargo machete`,
    `cargo llvm-cov --show-missing-lines` on new logic, clean-env `HOME=/homeless-shelter` test,
    `mutants-semver.yml` in kleinbem/mesh-llm-ci for new logic or public APIs, and local
    `revue diff <base>`);
  - the body has no `TODO` left and all PR cross-links are filled in;
  - the head branch is `kleinbem/<topic>` in Mesh-LLM/mesh-llm, not on the fork (#3017 and #3018
    went out from the fork on 2026-11-11 although write access existed; their CI then needed a
    maintainer's approval).
- **Checks from review history** (2026-11-09 review of all our PRs; each line is a miss a
  reviewer or bot had to point out):
  - **Sibling sites:** grep the whole repo for the construct you replace (e.g. `Client::builder()`)
    and for every producer and consumer of a changed format; list the sites and their count in
    Fix, and why any stay (#2577 missed two local clients, #2755 the validator, #2303 three Bash
    sites). Plugin endpoint models get their descriptor metadata in two places:
    `Node::plugin_inference_descriptors` (`mesh/announcements.rs`: gossip, MoA candidates) and
    `models/discovery.rs::collect_local` (the `/mesh/v1/models` catalog); a size added only to the
    first reached MoA but not the catalog, which only a live run showed (2026-12-11).
  - **Platforms:** code behind `cfg` is gated exactly like its callers, and Clippy `-D warnings`
    runs for the macOS and Windows targets of the touched crates, not only Linux (#2939:
    `dead_code` on Windows). Shell arrays expand as `${a[@]+"${a[@]}"}`, and a changed script's
    tests run under macOS `/bin/bash` 3.2 (#2303).
  - **Loopback HTTP clients** trust no CA roots, follow no redirects and ignore proxies, with a
    test for each property (#2491, #2492, #2577). Mesh code gets one from
    `mesh_llm_system::local_http::local_http_client_builder()`; Skippy code (now in
    Mesh-LLM/skippy) builds its own with the same properties.
  - **No vacuous passes:** assert that the path under test ran, so a fallback (`None`, a skip,
    an early return) fails the test instead of satisfying it (#2720). Test through the production
    entry point, not only the new helper: ndizazzo removes the wiring and reports a test that
    stays green (#3310, #3352, #3363, #3446, #3513, #3514).
  - **Path and environment predicates:** before opening, write down the directory, symlink,
    empty, relative, non-executable and non-UTF-8 cases (#2494, #2648, #2712, #2863, #2939).
    A value passed on to another program follows that program's rules (`upstream-contributing`,
    section 2).
  - **Invariants hold in tests:** a fixture doesn't loosen what the code guarantees (a child's
    cleared environment, no silent defaults) to make itself pass (#2939).
  - **Repo-wide rules** (AGENTS.md, docs): grep for code that legitimately breaks the rule and
    write the exception into it (#2754).
  - **"This API is gone"** only after checking every SDK entry point and its known consumers
    (#2564).
  - **Distribution-driven changes** are tested in the build environment of the distribution that
    drove them, with the patch applied; for our Nix-driven changes that is nixpkgs' package in the
    sandbox on x86_64-linux, aarch64-linux and aarch64-darwin (#2939: the darwin sandbox refused
    `/bin/sleep`, which runners never show). When more runs make a result more
    certain (repeats under load, more platforms), run them.
  - **Signal propagation and backpressure:** trace every upstream flag a new consumer relies on
    (e.g. `finish_reason == "length"` truncation, non-blank text after `strip_thinking`) back to
    its producer rather than assuming an intermediate struct populates it; reserve bounded queue
    permits before building or cloning payloads, and move owned buffers into result metadata after
    the last borrow ends (#3298).
- The human submitter reviews the change before it is opened. Never claim review or testing in
  their name that they did not do.
- PRs here open non-draft, so the independent review (`upstream-contributing`, section 6) runs
  before opening, not before ready: on #2690 it found two wrong numbers and a false doc claim.

## 5. CI on the pull request
Source: `.github/AGENTS.md`, `.agents/skills/manage-ci/SKILL.md` (both short since #3193) and
`.github/workflows/ci.yml`.
- Since #3193 (2026-11-28) one plain workflow, `ci.yml`, runs everything on every PR, with no
  planner: `Lint` (`just lint --locked`, Linux), `Test (<os>)` (`just test-rust --locked --no-fail-fast` on
  Linux, macOS, Windows), `Console` (`just test-ui`), `Dependency advisories` (`just deny`, since
  #3271), `Public website`, `Inference smoke (CPU)` (Linux, on a runtime built from the pinned
  Skippy commit: real completion, a two-node mesh, a model split across two serving nodes (#3261),
  losing a host (#3350) and losing a split stage (#3362)) and `CPU host smoke` (macOS, Windows x64
  and ARM64; skipped with a `Skippy-Ref:`). The Linux `Test` row also runs
  `just test-sdk-task-routing` (#3388); the Windows row also runs PowerShell tests (installer,
  chat script, split diagnostics; #3694) and a Node SDK path test (#3265). PRs run on
  GitHub-hosted runners, Depot only on `main` (#3278). The five
  required checks keep their names
  (`PR / Quality|Linux|macOS|Windows|Website`) and aggregate these jobs. The old planner's
  skipped platform rows (`macOS=skipped` on #2672) can't happen any more.
- **`Skippy-Ref:`** (#3224): a standalone line `Skippy-Ref: pull/<N>` (or branch, tag, full SHA)
  in the PR body runs all Rust checks against that Skippy revision. It is test-only: the five
  required checks fail while it is there, even with every job green. Before merge the Skippy
  change lands, the pin moves, the line goes, and a fresh full run passes. After a new Skippy push
  start a fresh full run; a failed-jobs rerun keeps the old selection.
- **Write access since 2026-11-01** (i386 gave Martin write access to Mesh-LLM/mesh-llm, so CI runs
  without approval; #2751):
  - New PR branches go to the upstream repository, named `kleinbem/<topic>` (others use their own
    prefix: `brody/`, `astrid/`); CI then starts on every push without an approval.
  - The fork (`fork` remote, kleinbem/mesh-llm) stays for the PRs opened from it until they merge,
    and for scratch work nobody upstream should see: `preflight-*`, stress tests, probes. Never push
    scratch branches upstream: they clutter the branch list and can start CI.
  - Write access is trust, not a shortcut: never push to `main` or to someone else's branch, never
    merge (Martin is listed in `MAINTAINERS.md` since #3329, but others still merge our PRs), no
    force-push on a PR under review beyond the usual rebase.
  - A red lane that the change doesn't cause (a known flaky test): rerun only the failed jobs,
    `gh run rerun <run-id> -R Mesh-LLM/mesh-llm --failed`, after checking the failure (root
    `AGENTS.md`). With write access this also works on runs of the old fork PRs (#3018, 2026-11-12).
    A recurring flake gets an issue with the cause and the affected runs (#3028).
  - The repository deletes merged head branches (`delete_branch_on_merge`); delete a
    `kleinbem/<topic>` branch yourself only when its PR is closed without merging.
- Fork PRs (the ones opened before write access) wait in `action_required` until a maintainer
  approves the run, and each new push can need approval again: push once the change is complete,
  not in small steps. Runs left unapproved are closed as "failed" (zero jobs) when the PR merges;
  those notification emails are harmless.
- No self-imposed open-PR queue cap: open ready fixes upstream as soon as they pass pre-flight and
  review rather than holding them locally where they get lost when sessions close. Still group
  fixes by cause (one PR for a class of sandbox failures) rather than one PR per test
  (`nixpkgs-packaging` Phase 2).
- A newer push cancels the running PR run (`cancel-in-progress` for `pull_request`); a
  cancelled run is not a failure of its own. The matrices don't fail fast.
- `stale-prs.yml` closes a non-draft PR after 7 days without an update (warning, `stale` label,
  after 5); drafts are exempt.
- CodeRabbit reviews every PR within minutes. Read its comments: fix what is sound, or reply with
  the reason; don't leave them unanswered. It tends to ask for backward compatibility with
  features that were never released; a maintainer said to take that with a grain of salt (#2132).
  Its "Docstring Coverage" pre-merge warning counts every function a diff touches; maintainers
  merge with 0% (#2629, #2662, #2677), so don't add doc comments to untouched logic for it.
  Some findings exist only in its review body ("Nitpick comments: N", "Outside diff range"), not
  as threads: read every CodeRabbit review body after a push (#2696).
- A maintainer (ndizazzo) reviews with ranked findings (`[P2]`, `[P3]`), each reproduced at the
  head (#2511, #2513, #2565); a P2 can come with "changes requested" (#2422, #2565), P3s are
  usually marked non-blocking. Answer each like a CodeRabbit comment: fix, or one line why not.
  He checks what CodeRabbit raises and the PR declines, and platform edge cases: Windows ACLs
  (#2684), a running executable renamed or deleted (#2673). Since 12-18 Virgile-pct approves and
  merges most of our PRs (#3442, #3456, #3457, #3489, #3490, #3599, #3614), i386 the others.
  i386 reviews the same way, with the sequence of steps he reproduced (#3500, #3652, #3683).
- Merge times, 2026-12-01 to 12-25: 230 PRs merged, 99 of them from forks at a median of 32 h
  (a quarter within 8 h, a quarter over 80 h); 22 were ours. 12-25 to 2027-01-01: 112 merged, 67
  from forks at a median of 21 h (a quarter within 6 h, a quarter over 35 h); 7 were ours.
  Duplicates are closed in favour of the earlier PR (#3431 for #3429), or by their author for a
  PR that goes further (#3689).
- A push keeps earlier approvals: main's ruleset has `dismiss_stale_reviews_on_push: false` and
  `require_last_push_approval: false` (checked 2027-01-01; approvals survived force-pushes on
  #2528, #2577 and #2605; it dismissed them in #2073 and #2257, so recheck with
  `gh api repos/Mesh-LLM/mesh-llm/rules/branches/main`). On a fork PR each push still needs a
  maintainer to approve the CI run again, so push only complete changes there, and don't touch a
  PR that is approved and green just to rebase it. Upstream branches need no approval, but each
  push still runs their CI: push complete changes there too.
- Keep "Allow edits by maintainers" on: maintainers fix PRs themselves, and on #2156 they had to
  ask for a cherry-pick because it was off.
- `main` moves several times a day, so the rebase before every push (`upstream-contributing`)
  matters here more than anywhere.
- A PR opened before 2026-11-28 runs the old planner CI from its own head until rebased; rebase
  it onto main (which has no `ci/` catalog any more) before expecting a green run. On fork PRs
  each push needs CI approval again, so rebase all affected PRs in one go, pre-flight first.
- Maintainers push commits to PR branches (#2444). Fetch the branch's remote (`origin` for an
  upstream branch, `fork` for an old fork PR) before any further push and build on its head;
  pushing a stale local bookmark would overwrite their work.

## Review checklist
For the review before ready (`upstream-contributing`, section 6):
- **No agent attribution** in commits or the PR body, per our default (section 3; upstream
  stopped enforcing it in #3109).
- Title and commits are clear and user-focused; a conventional prefix is optional (AGENTS.md).
- The repository's patterns (section 1): settings vs env overrides and their tripwires, file size
  rule, atomic persisted state, additive protocol and plugin API changes, every request route
  covered, Skippy changes in Mesh-LLM/skippy, gate tests that prove the gated work doesn't happen,
  docs following code in every place that has them.
- Claims: test counts and behaviour in the body reproduce at the head commit.
- Template sections filled (Original problem, Diagnostics naming the introducing PR, Fix,
  Validation with only run boxes ticked); no `TODO` left.
- The "right before opening" list in section 4, and the pre-flight on the exact head.
- The independent reviewer's brief asks about sibling sites, `cfg` gating per platform, the
  code's invariants, the repo's own rules and the rules of any program a value is passed on to,
  not only whether the change works.
- No `Skippy-Ref:` line left in the body when the PR is meant to merge (section 5).
- New or changed tests pass the clean-build-environment list (section 1).
