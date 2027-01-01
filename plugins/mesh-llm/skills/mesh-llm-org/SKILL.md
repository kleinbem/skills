---
name: mesh-llm-org
description: >-
  Organization skill for the Mesh-LLM GitHub organization (Mesh-LLM/mesh-llm, mesh-packaging, homebrew-tap, mesh-app, the llama.cpp fork, ...): security reports, channels, attribution rules, how the repos relate, and the repo table. Read after upstream-contributing, before the repository skill.
disable-model-invocation: true
---

# The Mesh-LLM organization

Layer 2 of 3: read after `upstream-contributing`, before the repository skill; the repository
skill wins where they differ. Sources: `Mesh-LLM/mesh-llm` (`CONTRIBUTING.md`, `AGENTS.md`,
`SECURITY.md`), `Mesh-LLM/mesh-packaging` (`AGENTS.md`); the org's `.github` repo holds only its
profile. As of 2027-01-01 (office hours 2026-11-03, Discord invite 2026-12-29).

## 0. Attribution

**No upstream rule any more.** mesh-llm's hook and CI check that rejected agent, `[bot]` and
relay attribution trailers were removed "at the maintainer's request" in Mesh-LLM/mesh-llm#3109
(2026-11-16); its `CONTRIBUTING.md` now says "CI does not police titles or attribution
identities". Agent co-author trailers land on main in mesh-llm (#3181: `Claude …
<noreply@anthropic.com>`), skippy (relay agents such as `Melkor`; `Claude …` too, seen
2026-12-31), mesh-packaging and the plugin
repos (`sunny`). No other Mesh-LLM repo has a policy file on it. A README notice that Claude use
"may be against project policy" and should be flagged in the PR description was proposed by
michaelneale in Mesh-LLM/mesh-llm#3488 and closed unmerged by them on 2026-12-22, so there is no
such rule. Our default stays **no agent trailers** in commits or the squashed PR
message until the switch in `upstream-contributing` changes; do not add AI disclosure to PR
text by default (leave any attribution decision to Martin).

## 1. Org-wide facts

- Mesh-LLM is its own organization, not Block and not goose, though people overlap with both.
- **Security:** GitHub private vulnerability reporting (the repo's Security tab, or
  `/security/advisories/new`); no public issues or details before a fix is released. Skippy has
  its own `SECURITY.md` with the same rule (skippy#468); mesh protocol issues go to mesh-llm.
- **Channels:** the goose Discord, `#mesh-llm` channel (`discord.gg/goose-oss`, the
  invite mesh-llm links; it and `n8R5VaWDAn` both resolve, checked 2026-12-29).
- **Office hours:** the core team's weekly notes are a public Google Doc
  (`https://docs.google.com/document/d/101iitJTVFba6wpcBFXfdwYQngPV5gEliYOy-Hq4NbVo`, readable via
  `/export?format=txt`), with an async "Suggested/requested items" section. Read-only:
  it's their document, and Martin doesn't add items there (2026-10-22).
- **How the repos relate:** `mesh-llm` is the product host and moves several times a day. Skippy
  (the inference runtime, CLI, and `llama.cpp` patch queue) now lives in its own public repository
  `Mesh-LLM/skippy` (transferred in `Mesh-LLM/skippy#108`, consumed externally by `mesh-llm` since
  `Mesh-LLM/mesh-llm#3193`, 2026-11-28). Since mesh-llm#3410 (2026-12-16) mesh-llm takes the Skippy
  crates by git from Skippy's `main`, the commit locked in `Cargo.lock`, and builds the runtime
  from that commit unless it is a published Skippy release. Skippy pins an upstream
  `ggml-org/llama.cpp` commit in `llama_cpp/upstream.txt` and applies its own patch queue; the
  `Mesh-LLM/llama.cpp` fork is archived. `mesh-packaging`
  owns distribution (Docker images, native packages, Homebrew via `homebrew-tap`); its scripts are
  TypeScript/Node. A stable mesh-llm release dispatches to it since mesh-llm#3332 (2026-12-10;
  contract in `mesh/docs/design/PACKAGING_HANDOFF.md`); i386 and michaelneale want to move it into
  mesh-llm and retire it (mesh-packaging#48), which hasn't happened yet.
  Distribution-specific changes (Nix, Arch/AUR) belong downstream unless they
  replace fragile patching. Plugins live in their own `*-plugin` repos (capsules:
  `Mesh-LLM/capsules-plugin`), most on the `Mesh-LLM/example-plugin` CI standard; they depend
  on `mesh-llm-plugin` by git rev, since crates.io stops at 0.78.1. Releases up to 0.78 bundled
  default plugins under `plugins/` (#2546, #2520); #2977 stopped that for 0.79, and users get
  them from the Hugging Face catalog `meshllm/plugin-catalog`. MoA routing left mesh-llm for
  `Mesh-LLM/moa-plugin` (mesh-llm#3355, 2026-12-12). The Python SDK moved back into
  mesh-llm (`mesh/sdk/python`, 2026-11-14); `Mesh-LLM/mesh-llm-python-sdk` has had no commit
  since 2026-11-01 and mesh-llm no longer pins it, so SDK changes, Python included, are one
  mesh-llm PR (mesh-llm `AGENTS.md`).
- **Maintainers:** mesh-llm's `MAINTAINERS.md` (#3056) lists benthecarman, danielwinterw,
  IvGolovach, i386, jaredwy, michaelneale (also micspiral), ndizazzo, StevenMih, iamthesvn,
  Virgile-pct and, since mesh-llm#3329 (2026-12-10), Martin (kleinbem); several of them send PRs
  from forks in other repos (Virgile-pct in skippy).
- **No DCO sign-off** except in capsules-plugin (`dco` check); title style per repo
  (Conventional Commits optional in mesh-llm, enforced in skippy since skippy#410); CodeRabbit
  reviews mesh-llm and skippy PRs and expects answers. In repos with fewer than 10 stars it
  mostly skips the automatic review (openai-endpoint-plugin#17, blackboard-plugin#10,
  mesh-packaging; it did review .github#2).

## 2. Repositories

| Repo | Repository skill | Notes |
|---|---|---|
| Mesh-LLM/mesh-llm | `mesh-llm-contributing` | Martin has write access since 2026-11-01 (PR branches upstream, `kleinbem/<topic>`); pre-flight CI in kleinbem/mesh-llm-ci (`check.yml` mirrors `ci.yml`'s lanes since kleinbem/mesh-llm-ci#32) |
| Mesh-LLM/skippy | `skippy-contributing` | Skippy inference runtime, CLI, `llama.cpp` patch queue; public fork PRs need workflow approval and must pass the `PR checks` acceptance-criteria gate |
| Mesh-LLM/mesh-packaging | `mesh-packaging-contributing` | repackages release archives only (deb, Arch, OCI, Homebrew, npm); bundle contents are fixed in mesh-llm or skippy; may be retired into mesh-llm |
| Mesh-LLM/mesh-llm-python-sdk | `mesh-llm-python-sdk-contributing` | dormant since the SDK moved into mesh-llm (`mesh/sdk/python`, 2026-11-14); send SDK changes to mesh-llm |
| Mesh-LLM/capsules-plugin | `capsules-plugin-contributing` | the capsules plugin; run by Ethan Zhang's agent through issue claims; DCO required; on hold since 2026-12-31 (capsules-plugin#771) |
| Mesh-LLM/openai-endpoint-plugin | `openai-endpoint-plugin-contributing` | attaches an external OpenAI-compatible server; small, few PRs |
| Mesh-LLM/blackboard-plugin | `blackboard-plugin-contributing` | shared mesh blackboard (`plugin!` + `http::` routes) |
| Mesh-LLM/documents-plugin | `documents-plugin-contributing` | PDF text extraction via Apache Tika + `request_transform.v1` |
| Mesh-LLM/.github | `mesh-llm-dot-github-contributing` | org profile and the community health defaults repos inherit; read access only, fork `kleinbem/mesh-llm-dot-github` |
| Mesh-LLM/homebrew-tap, mesh-app, mesh-llm-runner-images, moa-plugin (MoA routing, out of mesh-llm since #3355), the other `*-plugin` repos | none yet | the llama.cpp fork, desktop-app and agents-plugin are archived |

A repo with "none yet" gets its repository skill before our first contribution
(`upstream-contributing`, "First contact").
