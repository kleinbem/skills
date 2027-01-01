---
name: llama-cpp-contributing
description: Use when preparing, reviewing or discussing an issue, patch or pull request for ggml-org/llama.cpp (ggml, llama, server, tools, conversion, nix packaging), or when a llama.cpp change is needed for MeshLLM's patch queue or the nixpkgs runtime; it follows llama.cpp's AI usage policy, which limits what an agent may do, and its issue, test, title and PR-template rules.
disable-model-invocation: true
---

# ggml-org/llama.cpp Contribution Workflow

Layer 3 of 3: read `upstream-contributing` and `ggml-org` first (as files, `~/.agents/skills/<name>/SKILL.md`).
This skill holds only what is specific to llama.cpp and wins where they differ.

Its AI rules (section 0, `AGENTS.md`) add to the shared workflow: Martin confirms every commit,
push, PR, comment and issue one by one, and every public text ends with a `Written with` footer.

Sources of truth in the repo: `CONTRIBUTING.md`, `AGENTS.md` (`CLAUDE.md` was removed in #34198),
`.github/pull_request_template.md`, `.github/ISSUE_TEMPLATE/` (six forms), the repo-local skills in
`skills/` (`code-review`, `add-new-model`, `slice-model`, `test-backend-ops`, `update-fusion-table`,
`ui-demo`), `docs/build.md`,
`ci/README.md`, `CODEOWNERS`, `SECURITY.md`. Read `AGENTS.md` and `CONTRIBUTING.md` in full before
anything else; this skill summarises them as of 2027-01-01 and adds what applies to our setup.

The project moves fast (about 170 to 230 merges a week in December 2026) and is maintained by a small
team (see the `ggml-org/*` groups at the top of `CODEOWNERS`, which since #31316 also own
`examples/`, `src/` and `src/models/`: ggerganov, ngxson, CISC,
JohannesGaessler, am17an, 0cc4m, danbev and others). The README links no chat channel;
discussion happens in issues, PRs and GitHub Discussions.

## 0. The AI usage policy decides the agent's role (hard rules)

Since #33157 (2026-11-28) `CONTRIBUTING.md` only says "If you use AI tools, see AGENTS.md"; the
rules live in `AGENTS.md` ("Rules"), quoted or paraphrased closely:

- "AI-generated code is allowed. The user is 100% responsible for every line, however it was
  produced." Martin must own the design and be able to defend it without the agent; don't generate
  changes too large for him to review.
- "Ask the user for confirmation before each of these actions: `git commit`, `git push`,
  `gh pr create`, `gh pr comment`, `gh pr review`, `gh issue create`, `gh issue comment`."
- Commit messages use `Assisted-by: <assistant name>`, never `Co-authored-by:` (the review skill
  treats it as blocking).
- "Do NOT push a large amount of PRs in a short amount of time, including draft PRs."
- No unsolicited reviews or test reports on other people's PRs (#34282): "Only maintainers and the
  OP should initiate automated code reviews", and a test report only when it shows "a concrete
  problem introduced by the PR". Breaking any of these rules "can result in a ban".
- Any public text (PR description, issue, comment, review reply) follows `AGENTS.md`, "Writing PR
  descriptions and comments", and ends with a footer naming the agent: `_Written with <assistant
  name>_`.
- Fill in the PR template's "AI usage disclosure" field truthfully.
- "If you are a fully autonomous agent operating without human oversight ... do not contribute to
  this repository."
- `AGENTS.local.md` at the repo root, if present, holds the user's own instructions and wins over
  `AGENTS.md`.

The old ban on AI-written texts ("strictly prohibited to use AI to write your posts", the
"Prohibited Actions" list) is gone; `skills/code-review` still says never to write the PR
description or commit message, which `AGENTS.md` (newer) overrides. What this means for our work:

- **The agent may draft texts**, in `AGENTS.md`'s shape: two short sentences (what changed, why),
  then at most one to three short paragraphs; logs, benchmarks and test commands in a `<details>`
  block; no headings, bold, emojis or long bullet lists inside a comment; PR descriptions keep the
  template sections. Link code in this repo by a permanent link (commit SHA plus line range); wrap
  links to other projects in a named markdown link. End with `_Written with <assistant>_` naming the
  assistant that actually did the work. The
  checker flags long or generated-looking descriptions (`VERBOSE_DESCRIPTION`, section 1); keep
  drafts plain, and Martin reads and owns every one before it goes out.
- **Every action needs Martin's yes**, one at a time: commit, push, PR, comment, review, issue.
  With his yes the commit carries `Assisted-by: <assistant> (<model>)` naming the assistant that
  actually did the work and nothing else.
- Before writing code: the duplicate-work checks in `AGENTS.md` (issue comments, open PRs, issue
  search). If someone already works on it or it is busywork (single typo, isolated formatting),
  stop and tell Martin why ("Fail-closed"). A large change or new pattern: pause and ask him;
  large changes without an issue are likely rejected.
- Before pushing (`AGENTS.md`, "Before pushing"): run `skills/code-review/SKILL.md` on the full
  diff and fix what it finds, remove stray files (notes, plans, logs), one logical change per PR
  with the smallest scope (section 1 lists what must be split). The one-open-PR limit for new
  contributors no longer applies to Martin (#30981 merged 2026-10-22).
- Short and plain; ASCII only in code and comments (no em dash, no unicode arrows, `x`, `...`);
  comments in simple wording ("ASD-STE100 Simplified Technical English"), never hard-wrapped to a
  column: the checker flags the exact lines (section 1).

## 1. Before starting

- Search first: `gh search issues --repo ggml-org/llama.cpp <terms>` and `gh search prs ...`.
  Duplicates are closed without questions; a PR that overlaps an open one gets "Overlaps #N"
  (#30748).
- **Features start as an issue** (enhancement form), not a PR; `CONTRIBUTING.md` dropped the line
  in #33157, but `skills/code-review` still flags a nontrivial feature without one and `AGENTS.md`
  warns that large changes without an issue are likely rejected; the automated PR checker flags
  them too.
- **Bug-fix PRs need a reproducible issue and usually a regression test** that fails before the
  change (`CONTRIBUTING.md` since #33157; before, "Fixes without a test may be closed without
  review").
- Build fixes are the exception in practice: a missing `#include` with a compiler log merged
  the same day without an issue or test (#23857 clang-tidy `<algorithm>`, #29597 `<functional>`
  on Gentoo/libc++, both first-time contributors); #25220 and #22810 linked an issue and took
  3–5 days. Put the reproducer (compiler, flags, error line) in the PR. Upstream builds `llama`
  as a unity build (`UNITY_BUILD ON`, batch 16, a target property since #28091, so
  `-DCMAKE_UNITY_BUILD=OFF` doesn't change it); reproduce per-file with
  `set_target_properties(llama PROPERTIES UNITY_BUILD OFF)` or one `g++ -c` call.
- New CLI flags or public API (`include/llama.h`) carry a higher bar (`skills/code-review`): say
  why no existing mechanism does the job. Model-specific CLI arguments are not allowed; model behaviour comes from GGUF
  metadata. A new CLI tool (a binary under `tools/` or `examples/`) is "a no-go without a prior
  discussion with maintainers" (#34445); extend an existing one.
- New contributors (no merged PR yet): at most 1 open PR, no trivial fixes (typos, formatting).
- One PR per feature or fix. New model or feature support: CPU backend only in the first PR, other
  backends as follow-ups. Since #34445 also split: `llama-server` changes out of a new-model PR,
  Jinja engine changes (`common/jinja`) into their own PR, and save/load, perf, memory work or
  refactors after the model's first PR. A new `ggml_type` needs the full package from `CONTRIBUTING.md`
  (GGUF sample on Hugging Face, perplexity, KL divergence, CPU performance data).
- The `ggml-gh-bot` "automated PR checker" comments on opening and the PR is closed when it hits:
  more than one open PR from a new contributor (`PR_LIMIT`), several backends in one PR
  (`DUAL_BACKEND`), a large change without prior discussion (`LARGE_CHANGE`) (#30908, #30907,
  #30763, #30690, #30650), template sections missing (`PR_TEMPLATE`, #31017, #31122), "Allow
  edits by maintainers" off (`MAINTAINER_CAN_MODIFY`, #31017, #31135), or a description that reads
  like pasted AI output (`VERBOSE_DESCRIPTION`, which replaced `AI_DETECTED` around 2026-11-29, #33313): it
  lists what it counted, such as 279 words outside code blocks, headings, bullets starting in
  bold, em dashes or text hard-wrapped at a fixed width (#35552, #35719, #35832).
- The bot also posts "Your AI agent does not seem to follow AGENTS.md" (`AGENTS_MD`)
  and names the violation: hard-wrapped code comments by file and line (#35694, #35719, #35832), or
  a `Co-authored-by:` trailer of an assistant (#35684, #36098).

## 2. Designing and writing the change

Follow `AGENTS.md` and `CONTRIBUTING.md`, which `skills/code-review/SKILL.md` turns into
checklists per area (new model, ggml/backend, public API, server, Llama Chat (`ui/apps/chat`),
multimodal, tests, and a mandatory security pass). Read that skill completely for the touched area;
for `tools/server/` and `tools/mtmd/` it requires their `README-dev.md` too. Its "Prior review
context" step (since 2026-11) reads the review comments on recent PRs that touched the same lines
(`git log -n 20 -- <file>`, `gh pr view <n> --comments` and `gh api --paginate repos/ggml-org/llama.cpp/pulls/<n>/comments`
for inline line comments) and checks the diff against them. Its
output is private notes for Martin. The rules reviewers cite most:

- Keep it simple: "a simpler change that does 90% of the job is often preferable to a complex one
  that does 100%". Basic `for` loops, no fancy STL, avoid templates; no third-party dependencies,
  extra headers or files. Reviewers strike checks in a backend op that the other ops don't have or
  that the spec guarantees (#35681, #36326).
- Reuse existing infrastructure; no new subsystems or invasive changes without discussion. Read all
  relevant files first so the change blends in; a new pattern needs the user's confirmation and
  will likely be rejected without prior discussion.
- Style: 4-space indentation, brackets on the same line, `void * ptr`, `int & a`, no trailing
  whitespace, vertical alignment; `snake_case`; names optimise for the longest common prefix
  (`number_small`, not `small_number`); enum values upper case with the enum name as prefix;
  `<class>_<action>_<noun>` for functions; sized integers (`int32_t`) in the public API;
  `struct foo {}`, and in C++ no optional `struct`/`enum` keyword. `clang-format` (v15+) when in
  doubt; C/C++ file names kebab-case, Python lowercase with underscores.
- Comments: write the code first, then comment only what is non-obvious, in one or two lines, no
  hard-wrapping to a column, no comments that restate the code or refer to "the task". Copied code
  keeps its original comments and gets none added.
- Tensors are row-major; `ggml_mul_mat(ctx, A, B)` computes `C = B A^T`. Don't hack RoPE with a
  custom sin/cos. In `src/models/` apply RoPE with `build_rope(cur, pos, il)`, per-layer
  differences in a `get_rope_params` override, not a direct `ggml_rope_ext` call (#31683: the KV
  shift reads the same params). Don't end a text model graph with `ggml_build_forward_expand` on
  `t_logits`/`t_embd` (#31375).
- Tests: into an existing test file, no new test system, nothing time-sensitive, nothing that
  inflates CI time or downloads big models. A changed or new ggml operator gets `test-backend-ops`
  cases (in the op group's file under `tests/test-backend-ops/`, fusions in `fusion.cpp`; split in
  #35075) and must agree across at least two backends; also update `docs/ops.md` and the backend's
  `docs/ops/*.csv`. New kernels come with throughput numbers. New cases must reach the new code path
  on the tested backend: reviewers find cases that fall back to the old path or print "not
  supported" (#33613, #35548). CI checks the CUDA (since #36126) and Metal fusion counts against
  `tests/fusion/<BACKEND>.csv` (`models-check.yml`; `skills/update-fusion-table` re-records it).
- Code shared by several models (graph helpers, KV cache, model loading, sampling, chat parsing):
  check every caller, test the affected models with real weights or a slice (`skills/slice-model`)
  and name the tested models in the PR description; a missing test or statement is a blocking
  finding (#34445).
- Extend an existing source file before adding one, no `mutable` to work around `const`, and in the
  server keep feature logic out of `server.cpp` (it goes into the matching `server-*.cpp`) (#34445).
- Minja does not exist here; the Jinja engine is `common/jinja`.
- CUDA (`ggml/src/ggml-cuda/`, `AGENTS.md` "CUDA" since #36042): a statement such as `(void) 0;`
  between an `if constexpr` and a following `#pragma unroll` (nvcc up to 12.6 drops the pragma);
  `GGML_CUDA_RESTRICT`, not raw `__restrict__`, in kernels that use Programmatic Dependent Launch.
- Security pass on every diff: GGUF metadata, tensor shapes, tokenizer input, server and RPC fields
  are attacker-controlled; bound them before use (the skill lists the patterns). Recursion over
  request JSON, grammars, templates or regexes needs its own depth bound in the function itself
  (`COMMON_RECURSIVE_LIMIT`, `JINJA_RECURSIVE_LIMIT`, `GRAMMAR_RECURSIVE_LIMIT`), a blocking
  finding since #31153.
- Model tensors in the public API: names in `tensors_by_name` are not unique. A tied output weight
  (`TENSOR_DUPLICATED`) in another buffer type than `token_embd` gets a second tensor that is also
  named `token_embd.weight`. Qwen3-0.6B on Vulkan with `-ngl 99` has one in `Vulkan0` and one in
  `Vulkan_Host`. A by-name getter returns whichever comes first, so expose an index and let the
  caller check `t->buffer`. The old `llama_get_model_tensor(model, name)` was removed in #10784
  (#32951).

## 3. Building and testing on NixOS

- The repo has a `flake.nix` (packages `default`, `vulkan`, `cuda`, more under
  `.devops/nix/`), so `nix build .#default` and `nix develop` work out of the box; the CUDA
  package needs `allowUnfree`. A Jetson example (`cudaCapabilities = [ "7.2" ]`) is in the flake's
  comments.
- Plain CMake inside a shell: `nix shell nixpkgs#cmake nixpkgs#ninja nixpkgs#gcc nixpkgs#pkg-config`
  (add `nixpkgs#python3` for Vulkan), then `cmake -B build -DGGML_NATIVE=OFF` and
  `cmake --build build -j`; tests with `ctest --test-dir build`. Take the configure flags from
  nixpkgs' `llama-cpp` package when a backend is involved. `nix shell` doesn't set CMake's search
  path, so `find_package(Vulkan)` fails: pass the store paths, with
  `VH=$(nix build --no-link --print-out-paths nixpkgs#vulkan-headers)` and
  `VL=$(nix build --no-link --print-out-paths nixpkgs#vulkan-loader)`, as
  `-DGGML_VULKAN=ON -DVulkan_INCLUDE_DIR=$VH/include -DVulkan_LIBRARY=$VL/lib/libvulkan.so`. Use a
  separate build dir (`build-vk`); `/build*` is gitignored.
- Since #33639 (2026-12-14) the Vulkan backend builds a pinned Shaderc from source (Python 3, CMake
  3.22.1+) and compiles shaders at run time; `glslc` and SPIRV-Headers are no longer used. A
  sandboxed build passes unpacked sources with `-DGGML_VULKAN_SHADERC_SOURCE_DIR=<dir>`, as
  `.devops/nix/package.nix` does.
- After a rebase, rebuild every target you run. A test binary from the old base, run against the
  new `libllama`, segfaulted in `test-kv-cache` (#32951); after a rebuild it passed. The local
  `ctest -L behavior` also needs the tools and `mtmd` enabled (`test-chat` includes `mtmd.h`), and
  `torch` for the Python behavior tests (`test-kv-cache-scales`, `test-conversion-fp8`). Without
  them these tests fail for reasons unrelated to the change: name them as not run, don't count
  them as passed.
- The full CI locally: `bash ./ci/run.sh ./tmp/results ./tmp/mnt` (CPU), `GG_BUILD_CUDA=1` for
  CUDA (`ci/README.md`); heavy, run it on the workstation one at a time.
- nixpkgs' `editorconfig-checker` is v4 and reports 58 indentation findings in an unchanged
  `include/llama.h`. CI pins v3.0.3, so check only the lines you changed.
- Checks CI runs on every PR besides the builds: `editorconfig-checker` (v3.0.3), `flake8` with
  `flake8-no-print` and a Python type check for Python changes, and the model naming check
  (`src/llama-model.cpp` arch, class and `src/models/<name>.cpp` must match). C/C++ and CMake
  changes also get `Behavior Check` (#31036, Windows too since #31191): `ctest -L behavior -LE 'model|backend'` on a build
  with `-DLLAMA_FATAL_WARNINGS=ON`. The
  `.pre-commit-config.yaml` covers trailing whitespace, end of file, YAML and large files.
- Verify perplexity and performance didn't regress (`llama-perplexity`, `llama-bench`) when the
  change can affect them.
- Our hardware: x86_64 with an Intel iGPU (Vulkan) on nixos-nvme; aarch64 with CUDA 13 on
  JetPack 7 on orin-nano (the SME-variant case); no AMD. Compare a failure
  against unmodified `master` on the same host before blaming the change.

## 4. Commits and the PR title

- PRs are squash-merged; the maintainer writes the squashed title as
  `<module> : <commit title> (#<pr>)`, for example `utils : fix typo in utils.py (#1234)`. Give
  the PR that shape from the start: a module from the wiki list (`llama`, `ggml`, `server`,
  `common`, `convert`, `ci`, `cmake`, `docs`, `tests`, `nix`, `model`, `sampling`, a backend such
  as `cuda`, `metal`, `vulkan`, `opencl`, `hexagon`, or a tool/example name), a colon with spaces
  around it, then a short lowercase description. Recent merged titles: `llama : place d2t by its
  set_rows use so it can stay on the GPU`, `ggml-cuda : support ssm_conv kernel size 7`,
  `metal : fix memory leaks and cleanup logic in GPU capture path`, `ci : remove superfluous
  webgpu jobs`.
- Commits inside the PR need Martin's yes each (section 0); concise, no verbose summaries
  (`AGENTS.md` shows a good and a bad example). `Assisted-by:` for AI help, never
  `Co-authored-by:` for an assistant.
- No DCO or sign-off. `[no release]` in the squashed title is the maintainers' choice.

## 5. The pull request

- Template: `## Overview` (what and why, concise but complete), `## Additional information`
  (related discussions; delete if empty) and `## Requirements`, which must not be deleted: the
  line agreeing to the contributing guidelines and `AI usage disclosure: YES/NO` with how AI was
  used. The agent may draft it in `AGENTS.md`'s shape with the `_Written with ..._` footer;
  Martin confirms before `gh pr create` (section 0).
- A perf change carries reproducible steps, the full `llama-bench`/`llama-perplexity` output in a
  `<details>` block and the hardware and backend, "with no headline-style claims" (#34445).
- Keep "Allow edits by maintainers" on; maintainers push to contributor branches.
- A stale PR gets attention again by rebasing it onto current `master`.
- Fork CI waits for a maintainer, also with a merged PR (#30981). After every push, all nine
  workflows show `action_required` and only the two labeler bots run (#32951, 2026-12-14). Don't
  hold a reply until CI passes: post it after the local checks. A watcher on
  `repos/ggml-org/llama.cpp/actions/runs?head_sha=<sha>` sees when the runs get approved.
- Labels: maintainers set `merge ready` (fast merge without two independent reviews), the
  `draft` label converts a PR to draft, backend and area labels (`Nvidia GPU`, `Vulkan`, `server`,
  `nix`, `python`, `ggml`, `model`), and `Review Complexity : Low/Medium/High`.
- `ggml/` changes usually need two maintainer approvals; that is normal.
- Consider adding yourself to `CODEOWNERS` for the area you want to keep maintaining; a merged PR
  is a long-term commitment and maintainers rely on the author's insight for the merge decision.

## 6. Issues

- Forms: `010-bug-compilation`, `011-bug-results`, `019-bug-misc`, `020-enhancement`,
  `030-research`, `040-refactor`. The bug forms require Name and Version (`llama-cli --version`),
  operating systems, GGML backends, hardware, the problem with steps to reproduce, and the relevant
  log output; First Bad Commit and models are optional. `gh issue create` doesn't apply the forms,
  so Martin files them in the browser.
- An AI triage workflow (`ai-issues.yml`, opencode on a self-hosted runner) comments related
  issues on every new issue.
- Stale: issues are marked `stale` after 30 days and closed 14 days later unless labelled `bug`,
  `help wanted`, `good first issue`, `refactoring`, `research`, `roadmap` or `security`; PRs are
  never auto-closed.
- Security: `SECURITY.md` asks for a private security advisory for covered topics, but notes (as of
  2026-10-21) that the private disclosure program is disabled and fixes go in as public PRs; emails
  are ignored. Findings "an autonomous AI agent can surface on its own add little".

## 7. What the history shows (2027-01-01)

- Of the 40 newest merged PRs (merged 2026-12-29 to 2027-01-01), 31 came from forks. Hours from
  opening to merge for those: 0 and 1 (5 times each), 2, 2, 3, 4, 6, 7, 11, 12, 13, 13, 13, 15, 16,
  16, 22, 22, 22, 27, 29, 29, 32 (2026-12-24: 32 of 40, 0 to 40 h); a focused fix usually lands within a day.
- Of the recently closed fork PRs: five were closed after the automated checker's notice (PR limit,
  several backends, large change); one as "out-of-scope" by a maintainer (#30772); one for an
  approach a maintainer called ugly, with the maintainer doing it properly himself (#30849); one as
  overlapping another PR (#30748); one superseded by a faster merged patch (#30701); one because it
  would break builds without a toolchain (#30842).
- Closed 2026-11-28 to 12-01: several by their authors after a maintainer landed or pointed to
  another fix (#33257 for #33314, #33031 redone in #33367 because it hand-edited `vendor/`).
- Closed 2026-12-21 to 12-25 (28 fork PRs): six by their authors to stay within the new-contributor
  limit (#35475, #35650, #35673, #35674, #35677, #35424), others because a maintainer had or
  preferred another fix (#35428, #35432), because the bug came only from fuzzing ("Please don't
  submit PRs for fabricated issues", #35466), or for sheer size ("+26k lines ... in one PR is not
  acceptable", #35528).
- Closed 2026-12-28 to 2027-01-01 (21 fork PRs): five by their authors for the new-contributor
  limit (#36159, #36258, #36269, #36301, #36420), five after the checker's notice (#36098, #36103,
  #36370, #36428, #36468; four for the template), four as duplicates (#36191, #36368, #36401,
  #36415), one with only "Not sure who hallucinated this?" from a maintainer (#36272).
- Merged fork PRs are small and specific: one backend, one model, one op, one server fix.

## 8. Our setup and current threads

- Fork `kleinbem/llama.cpp` (create it on first use); clone to
  `~/Develop/github.com/ggml-org/llama.cpp` with jj colocated, remotes `origin` = upstream,
  `fork` = kleinbem. Branches go to `fork`; Martin opens the PR from there against `master`.
- llama.cpp reaches us twice: through nixpkgs' `llama-cpp`, and through MeshLLM's Skippy, which pins a
  llama.cpp commit in `llama_cpp/upstream.txt` of Mesh-LLM/skippy and applies its own patch queue on
  top; a fix merged upstream reaches MeshLLM with the next pin bump. Until then
  the nixpkgs `skippy-native-runtime` package carries a patch with a comment naming the upstream PR.
- SME variants (`GGML_CPU_ALL_VARIANTS` on aarch64 with GCC 13, issue #17403): #26103 (probes every
  ARM variant's march flags) fixes it but is still open; nixpkgs' `skippy-native-runtime` fetches
  its two commits via `fetchpatch2` until MeshLLM's pin includes it. Our own draft is superseded.
- Merged: our #30981, the missing `#include <algorithm>` in `src/models/clef.cpp` (hidden by the
  unity build); `CISC` merged it after 3 h (2026-10-22).
- Open (2027-01-01), both labelled `testing` and without a maintainer review: #32951 (tensor
  enumeration and per-layer KV geometry in `llama.h`) and #32893 (context memory for a `no_alloc`
  model with bound weights).

## Review checklist
For the review before ready (`upstream-contributing`, section 6). Its output stays private.
- `skills/code-review/SKILL.md` in self-review mode for the touched area, including its
  mandatory security pass (section 2).
- Simplicity and reuse: no new subsystem, dependency, header or file without discussion.
- Style and naming (section 2), `clang-format` when in doubt; comments only for the non-obvious;
  ASCII only.
- Tests in existing files; operator changes have `test-backend-ops` cases on two backends,
  `docs/ops.md` and the CSVs updated, throughput numbers for kernels.
- Shared model code: every caller checked, the tested models named in the PR description; a perf
  claim has steps, full output, hardware and backend (sections 2, 5).
- Size: Martin can review it line by line in the time the policy expects (an hour per 200-400
  LOC).
- The PR text keeps `## Requirements` with an honest `AI usage disclosure` line (section 5),
  follows `AGENTS.md`'s writing shape and ends with `_Written with <assistant>_` naming the assistant that did the work (section 0).
- Every commit, push, PR and comment had Martin's explicit yes; no batch of PRs (section 0).
