---
name: aur-contributing
description: Use when writing, building, adopting or updating a PKGBUILD for the Arch User Repository (AUR), co-maintaining someone else's AUR package, or filing AUR requests; covers the submission rules, PKGBUILD and Rust guidelines, split packages, .SRCINFO, building in clean containers with kleinbem/aur-packages, and our mesh-llm plans.
disable-model-invocation: true
---

# The Arch User Repository (AUR)

Layer 3 of 3: read `upstream-contributing` and `archlinux-org` first (as files,
`~/.agents/skills/<name>/SKILL.md`). This skill holds only what is specific to the AUR.

Sources of truth (read the relevant ones fully before acting): ArchWiki "AUR submission
guidelines", "Arch package guidelines", "PKGBUILD", "Creating packages", ".SRCINFO", "namcap",
"Arch User Repository"; the developer manual's package guidelines (manual.archlinux.page:
`package-guidelines/rust`, `/nodejs`, `/security`, `/vcs`); `man PKGBUILD`, `man makepkg`.
As of 2026-10-22; the Rust page, archlinux.org/news and section 8 rechecked 2027-01-01 (the wiki blocks
automated fetches).

The AUR has no pull requests, reviews or CI. Every pkgbase is its own git repo
(`ssh://aur@aur.archlinux.org/<pkgbase>.git`, `master` only); whoever maintains it pushes
directly, and "packages that violate the rules may be deleted without warning".

## 0. Hard rules

- Our AI rule from `archlinux-org`: the agent drafts and builds, Martin reviews every line, is the
  commit author and pushes; Martin writes comments, emails and requests.
- **Every push, comment, vote, request and email to a maintainer is a public step** that needs
  Martin's explicit OK. Commits are authored with the global git identity and are "very difficult
  to change after pushing": set `user.name`/`user.email` per repo before the first commit.
- Martin's AUR account: a dedicated SSH key (not the YubiKey sk key, not an existing key), in
  `~/.ssh/config` as `Host aur.archlinux.org`, `User aur`, `IdentityFile ~/.ssh/aur`.

## 1. Before starting

- **Is it in the official repos?** (archlinux.org/packages). Then it may not go to the AUR, except
  a variant with extra features or patches under another name with `conflicts=`.
- **Does it exist in the AUR?** (`curl -s "https://aur.archlinux.org/rpc/v5/info?arg[]=<pkg>"`).
  Maintained: suggest changes in a comment or to the maintainer; co-maintainers are added by the
  maintainer in the AUR web interface. Unmaintained: flag out of date; an
  orphan request is granted after two weeks without a reaction (automatically after 180 days
  flagged). Never upload a duplicate.
- **Naming:** a pinned release builds from source without suffix; VCS builds get `-git` (and
  don't commit mere `pkgver` bumps); prebuilt deliverables get `-bin`. Package names lower case;
  for Rust usually the binary's name.
- `x86_64` must be supported; other arches may be added.
- **Usefulness:** "if more than a few people would find this package useful".

## 2. Writing the PKGBUILD

- Header: `# Maintainer: Name <address at domain dot tld>`; previous maintainers and the original
  submitter become `# Contributor:` lines; co-maintainers list all current maintainers.
- A `LICENSE` file with 0BSD (the AUR default, needed for promotion to `extra`).
- Never install to `/usr/local`; no new variables or functions in the PKGBUILD unless needed
  (prefix own ones with `_`); `license=()` with SPDX identifiers.
- **Sources:** transparent upstream sources (RFC 0046): a release tarball or `git+https://…#tag=`;
  checksums for everything (`b2sums`/`sha256sums`), signatures where upstream signs.
- **Keep `build()`, `check()` and `package()` offline:** fetch in `prepare()` (or `source=`), as the
  Rust and Node.js guidelines show, so builds are reproducible and work in a clean chroot.
  Rust: `cargo fetch --locked --target host-tuple` in `prepare()`, then
  `cargo build --frozen --release` and `cargo test --frozen` (no `--release` in tests; add
  `--workspace` for workspaces; the Rust page also passes `--all-features` to both). Set
  `RUSTUP_TOOLCHAIN=stable` and `CARGO_TARGET_DIR=target` for users building outside a chroot. Mixed Rust/C/C++ projects: `options=('!lto')`. Unbundle `-sys`
  crates where possible (`OPENSSL_NO_VENDOR=1`, `ZSTD_SYS_USE_PKG_CONFIG=1`, ...).
- `depends` lists runtime libraries only (`glibc`, `libgcc`, `libstdc++`, the GPU runtime libraries,
  not a whole SDK); build tools go to `makedepends`; tests' tools to `checkdepends`. Don't use
  `gcc-libs`: it goes away with the next gcc release, replaced by split packages (`libgcc`,
  `libstdc++`, `libgomp`, …; archlinux.org/news, 2026-12-24).
- **Split packages:** one `pkgbase`, `pkgname=(a a-cuda ...)`, a `package_<name>()` per package
  with its own `depends`/`provides`/`conflicts`. Model for GPU variants: `extra/ollama`
  (`pkgname=(ollama ollama-rocm ollama-cuda ollama-vulkan ollama-docs)`, `options=('!lto')`;
  gitlab.archlinux.org/archlinux/packaging/packages/ollama). Renaming an existing package: keep
  the old names working with `provides`/`conflicts`; `replaces` only for a real rename.
- `namcap` on the PKGBUILD and the built package; fix what it reports or know why not.

## 3. Building and validating

- Our repo **kleinbem/aur-packages**: one directory per pkgbase, mirroring its AUR repo.
  `just build <pkg>` builds in a fresh `archlinux:base-devel` podman container as an unprivileged
  user with `makepkg --syncdeps --cleanbuild`, then runs namcap (an `E:` finding fails the build,
  kleinbem/aur-packages#23); packages land in `out/<pkg>/`.
  `just srcinfo <pkg>` regenerates `.SRCINFO`. A fresh container catches missing `makedepends`.
  `just chroot <pkg>` builds as an Arch package maintainer does, with `pkgctl` in a clean devtools
  chroot (needs root podman; kleinbem/aur-packages#25).
- Heavy or repeated builds go to GitHub's runners (free for public repos): the same container in a
  workflow, so the workstation stays free. Run what can run there; keep GPU and hardware tests
  local.
- Run the result, not only the build: install it in an Arch distrobox (`os dx::create-arch` in
  nix-config) and exercise it (for mesh-llm: `client-ready`, a short serve).

## 4. Commits

- Push only to `master`. Each commit must contain an up-to-date `.SRCINFO`
  (`makepkg --printsrcinfo > .SRCINFO`), or the AUR rejects the push.
- Bump `pkgver` (and reset `pkgrel=1`) for new upstream versions; bump `pkgrel` for packaging
  changes users need to rebuild for; don't bump for typo fixes.
- Commit messages are free-form; meaningful and short (`update: 0.79.0`, `ship the native
  runtimes`). Don't post a comment for every version update.

## 5. Changes to someone else's package; requests

- No PRs: describe the change in an AUR comment or email the maintainer, with a diff or a link to
  our tested PKGBUILD in kleinbem/aur-packages. Martin writes and sends it.
- Requests (package page, "Submit Request"): **deletion** needs a reason and supporting details;
  **merge** names the target pkgbase; **orphan** usually after two weeks flagged out of date. They
  go to the maintainer and the aur-requests list, where Package Maintainers decide.
- Review before upload: aur-general, the "Creating & Modifying Packages" forum or IRC
  `#archlinux-aur` on Libera Chat.

## 6. CI and bots

- None on the AUR side; the only server checks are `.SRCINFO` present and branch `master`.
- Automated updates are allowed at your own risk; they don't replace manual checks
  (license, dependencies), and malfunctioning accounts and their packages may be removed.

## 7. What the history shows (2026-12-12; versions and his PKGBUILD reread 2027-01-01, unchanged)

- AUR `mesh-llm`, `mesh-llm-vulkan`, `mesh-llm-cuda`, `mesh-llm-rocm`: maintainer luciddream
  (George Sofianos, on GitHub and the Mesh-LLM Discord `sofiageo`, one merged
  Mesh-LLM/mesh-llm PR #2089; not an upstream maintainer), no co-maintainers, 0 votes, no
  comments; `mesh-llm` follows each release within days (0.81.0-1 on 2026-12-11), the backend
  packages stopped at 0.79.0.
- His 0.81 `mesh-llm` runs `just build`: it downloads the pinned Skippy runtime in `build()`, builds
  the debug profile and installs only `target/debug/mesh-llm`. The runtime isn't packaged, so
  mesh-llm downloads it per user on first start. Also: license `Apache-2.0` (upstream:
  `Apache-2.0 OR MIT`), `patchelf` in `depends`, no `check()`, `x86_64` only.
- 2026-12-11 on Discord, he asked whether the backend packages can go; Virgile-pct confirmed:
  one package is enough, since mesh-llm downloads the runtime for the backend. He named offline
  installs, with `MESH_LLM_NATIVE_RUNTIME_BUNDLE_DIR`, as the only reason to keep them.
- Rerun: `curl -s "https://aur.archlinux.org/rpc/v5/info?arg[]=mesh-llm&arg[]=mesh-llm-cuda"`,
  `curl -s 'https://aur.archlinux.org/cgit/aur.git/plain/PKGBUILD?h=mesh-llm'`,
  `git clone https://aur.archlinux.org/<pkg>.git` (read-only, no account needed). Where Anubis
  refuses these, the GitHub mirror has the files but no votes or comments:
  `gh api -H "Accept: application/vnd.github.raw" "repos/archlinux/aur/contents/PKGBUILD?ref=<pkgbase>"`.

## 8. Our setup and current threads

- kleinbem/aur-packages (public, 0BSD) holds our PKGBUILDs; the AUR stays where users install.
- Martin's AUR account: not usable (2026-12-12). He mentions an old account he can't get into,
  and registration is closed (`archlinux-org`). Until that changes, anything we publish goes
  through an existing maintainer.
- **mesh-llm (since 0.81.0, kleinbem/aur-packages#16):** the layout follows the Skippy repo split
  (mesh-llm 0.81.0 has no `skippy/`; the runtime and the `skippy` CLI come from Mesh-LLM/skippy,
  and mesh-llm pins a Skippy release in `scripts/skippy-pin.sh`):
  - pkgbase `mesh-llm`: only the binary, release build, `depends` on
    `skippy-native-runtime=<pin>`; `prepare()` fails if the pin differs from `_skippy`.
  - pkgbase `skippy`: `skippy`, `skippy-native-runtime` (CPU), `skippy-native-runtime-vulkan`;
    pkgbases `skippy-native-runtime-cuda` and `-rocm` on their own. All are x86_64 only (#18) and built from the
    Skippy tag with its pinned llama.cpp (`bNNNNN` tag of `llama_cpp/upstream.txt`) and
    whisper.cpp; `prepare()` checks both pins.
  - Runtimes install to `/usr/lib/skippy/native-runtimes/`, which both binaries search relative
    to their own location (`<prefix>/lib/skippy/native-runtimes`, Skippy
    `crates/skippy-runtime-install/src/discovery.rs`); `/usr/lib/mesh-llm/native-runtimes/` is no
    longer searched. The runtime release is the Skippy workspace version, so every pin keys on
    `skippy-native-runtime`: GPU runtimes conflict with `skippy-native-runtime<>$pkgver`.
  - `just build mesh-llm` builds `skippy` first and installs it in the container
    (`scripts/local-deps.sh`), since `makepkg --syncdeps` can't get it from the Arch repos.
  - `-bin` pkgbases (`mesh-llm-bin`, `skippy-bin`, `skippy-native-runtime{,-vulkan,-cuda,-rocm}-bin`)
    repackage upstream's release archives unchanged and conflict with the source builds (#17).
  - `mesh-llm` ships a sandboxed system service with options in `/etc/conf.d/mesh-llm` (#20);
    `just service-test mesh-llm 9337 3131` starts it from the built packages.
  - CI durations on GitHub runners: `skippy` ~30 min, CUDA ~2h40, ROCm ~1h40. Scheduled runs: all
    packages every Monday (#23) and in the chroot every Wednesday (#25), `mesh-llm` and `skippy` from
    upstream `main` every night (`canary.yml`, #24).
  - On a bump: read the Skippy pin from mesh-llm's `scripts/skippy-pin.sh` and bump the three
    Skippy pkgbases to it. After 0.81.0 the script prints the commit and version resolved from
    `Cargo.lock`: mesh-llm tracks Skippy's `main` (Mesh-LLM/mesh-llm#3410), so the pin may be a
    commit between Skippy releases.
- **Skippy build gotchas** (`scripts/package-native-runtime.sh --build`):
  - `WHISPER_WORKDIR` must already be a clean checkout at the pin: point it at makepkg's
    `$srcdir/whisper.cpp`. Skippy only clones from `WHISPER_UPSTREAM_URL` when `WHISPER_WORKDIR` is unset.
  - `SKIPPY_NATIVE_RUNTIME_ARCHIVE=0` stops the release tarball.
  - Skippy dedups library aliases itself (`native-library-aliases.py`), so no symlink fix-up.
  - `env -u SOURCE_DATE_EPOCH` stays: ggml turns every x86 SIMD option off when it's set, which
    makepkg does (tracking: Mesh-LLM/mesh-llm#2691; upstream fixes #2920 and Skippy#249 were
    closed 2026-11-28 pending a generic design).
  - `skippy runtime list` has no `--json`; use the global `--output json`. `mesh-llm runtime list
    --json` exists.
  - Expected namcap warnings (0.80.13 build): runtime libraries "unstripped" (`!strip` on
    purpose: `manifest.json` checksums every file), `skippy` "Dependency may not be needed
    (skippy-native-runtime)" (it's loaded with dlopen, so namcap can't see it), and "Unused shared
    library ld-linux" on `usr/bin/skippy`. Anything else is new.
  - The GPU pkgbases need no cargo: the scripts only call cargo for the model package tool, and
    `--no-model-package-tool` skips it.
- **Contact with George** goes through the Mesh-LLM Discord (no AUR account for comments). Draft
  2026-12-12: a reply to his thread offering kleinbem/aur-packages (release build, packaged
  runtimes, CI), then a DM; co-maintainership once registration reopens.

## Review checklist
The AUR has no PRs: this review runs before Martin pushes (`upstream-contributing`, section 6).
- Package naming and the official-repos/duplicate checks (section 1).
- PKGBUILD (section 2): header and contributors, 0BSD `LICENSE`, SPDX `license=()`, transparent
  sources with checksums, offline `build()`/`check()`/`package()`, `depends` vs `makedepends`
  vs `checkdepends`, split-package `provides`/`conflicts`.
- `namcap` clean or each warning explained; fresh-container build passed (section 3).
- The installed package was run in an Arch distrobox, not only built.
- `.SRCINFO` regenerated, `pkgver`/`pkgrel` bumped correctly, per-repo git identity set, no
  agent trailers (section 4).
