---
name: ggml-org
description: >-
  Organization skill for the ggml-org GitHub organization (ggml-org/llama.cpp, ggml-org/ggml, ggml-org/whisper.cpp, llama.vim, llama.vscode, ...): the AI usage policies that limit what an agent may do (they differ per repo), where ggml changes go, security reports, and the repo table. Read after upstream-contributing, before the repository skill.
disable-model-invocation: true
---

# The ggml-org organization

Layer 2 of 3: read after `upstream-contributing`, before the repository skill; the repository
skill wins where they differ. Sources: each repo's `CONTRIBUTING.md` and `AGENTS.md` (the org's
`.github` repo holds only its profile). As of 2026-12-25.

## 0. AI usage: the strictest org we contribute to

Every ggml-org repo we looked at restricts AI, and the repos no longer share one policy: since
llama.cpp#33157 (2026-11-28) llama.cpp's `AGENTS.md` lets the agent write public texts, while
whisper.cpp keeps the old rules. Read the repo's own `CONTRIBUTING.md` and `AGENTS.md` first.
- **whisper.cpp** (`CONTRIBUTING.md`, "AI Usage Policy", unchanged): "It is strictly prohibited to
  use AI to write your posts for you" (bug reports, feature requests, PR descriptions, discussions,
  replies to humans). **Martin writes every text**; the agent gives him facts as notes, never
  paste-ready prose. It also **does not accept PRs that are "fully or predominantly
  AI-generated"** (AI only for corrections or repetitive expansions of what he already wrote;
  AI-generated then edited still counts as AI-generated). Repeated violations can mean a ban.
- **llama.cpp** (`AGENTS.md` since #33157): AI-generated code allowed; the agent asks Martin before
  each commit, push, PR, comment, review or issue; public texts follow its structure and end with
  `_Written with <assistant name>_`; no batches of PRs; no unsolicited reviews or test reports on
  other people's PRs (ggml-org/llama.cpp#34282). Details in `llama-cpp-contributing`.
- Shared: disclose AI use in the PR template's "AI usage disclosure" line, Martin reviews every
  line and can explain it, and fully autonomous agents must not contribute.

## 1. Org-wide facts

- **ggml changes go to llama.cpp:** `ggml-org/ggml` follows llama.cpp's contribution guidelines
  and asks for changes to the core ggml library (including its CMake build) as PRs to
  `ggml-org/llama.cpp`, where they are better tested and reviewed. ggml is synced from there.
- **Contributor levels** (whisper.cpp, same in practice for llama.cpp): contributors,
  collaborators (triage, own parts of the code via `CODEOWNERS`), maintainers (merge after code
  owner approval).
- **Security:** private advisory via the repo's Security tab where enabled; llama.cpp's
  `SECURITY.md` says its private program was disabled (2026-10-21) and fixes go in as public PRs.
  Read the repo's `SECURITY.md` before reporting anything.
- **Channels:** issues, PRs and GitHub Discussions; no chat channel is linked.
- **No DCO or CLA.**

## 2. Repositories

| Repo | Repository skill | Notes |
|---|---|---|
| ggml-org/llama.cpp | `llama-cpp-contributing` | AI code allowed with disclosure; agent texts with a `Written with` footer; also the place for ggml changes |
| ggml-org/ggml | none (use llama.cpp's) | send core changes to llama.cpp |
| ggml-org/whisper.cpp | none yet | **no predominantly AI-generated PRs**; texts by Martin |

A repo with "none yet" gets its repository skill before our first contribution
(`upstream-contributing`, "First contact").
