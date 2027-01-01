---
name: mesh-llm-dot-github-contributing
description: Use when preparing, updating, or reviewing a pull request to Mesh-LLM/.github, the organization's profile README and the community health defaults (security, contributing, support, issue and PR templates) its repos inherit.
disable-model-invocation: true
---

# Mesh-LLM/.github contribution workflow

Layer 3 of 3: read `upstream-contributing` and `mesh-llm-org` first (`~/.agents/skills/<name>/SKILL.md`).
This skill holds only what is specific to `Mesh-LLM/.github` and wins where they differ.

Sources of truth: the repo itself (no `CONTRIBUTING.md`, `AGENTS.md`, `CODEOWNERS` or workflows on
main), GitHub's page "Creating a default community health file", and mesh-llm's `SECURITY.md`,
`CONTRIBUTING.md` and `.github/` for wording. As of 2027-01-01: main holds only
`profile/README.md` and its logo; three commits, all by ndizazzo.

## 0. Hard rules

- No agent trailers, no sign-off, no disclosure line (org rule).
- Mesh-LLM is not an AAIF or Linux Foundation project yet: no text may say so, and no DCO
  requirement goes into the defaults (only capsules-plugin has one).
- Contacts and policies are the org owners' decision. Never invent a Code of Conduct contact;
  a placeholder keeps the PR in draft.

## 1. Before starting

- Martin has read access only: PRs come from the fork.
- A change here reaches every repo without its own file. List who that is first: check each
  repo's tree for its own `SECURITY.md`, `CONTRIBUTING.md` and templates.

## 2. Designing the change

- A repo's own file wins over the default. Issue templates are all or nothing: one valid file in
  a repo's own `.github/ISSUE_TEMPLATE/` turns off the whole default folder.
- `LICENSE` can't be inherited; the repo must stay public for the defaults to work.
- Use absolute links in inherited files, and wording that is true in any repo: no build
  commands, no product-only scope. Not every repo is Apache-2.0.
- Private vulnerability reporting is a setting per repo. On 2027-01-01 only mesh-llm, skippy,
  capsules-plugin, blender-plugin, mesh-llm-tray and distill-plugin had it on
  (`gh api repos/Mesh-LLM/<repo>/private-vulnerability-reporting`), so the default policy needs a
  route for the others.
- Template labels must exist in the target repos; `bug` and `enhancement` are GitHub defaults.
- Keep wording and the Discord invite the same as mesh-llm's.

## 3. Validating

- No CI; CodeRabbit is the only check (#2). Parse `config.yml` and the template front matter
  with `yq` and read the values: an unquoted ` #mesh-llm` is a YAML comment and cuts the text off.
- Check every link with `curl`. Links to files the PR adds return 404 until it merges.
- Diff `CODE_OF_CONDUCT.md` against the Contributor Covenant original: only the contact differs.

## 4. Commits and pull requests

- No title rule and no PR template on main; a plain imperative title.

## 5. What the history shows

```bash
gh pr list -R Mesh-LLM/.github --state all --json number,author,state,createdAt,mergedAt
```

- As of 2027-01-01: one pull request, ours: #2 (mesh-llm's security policy and templates as org
  defaults, opened 12-29). CodeRabbit had no findings, michaelneale approved it on 12-30, and it
  is not merged yet. Open issues: #1 (checksums and attestations in plugin releases) and ours,
  #3 (new files and open decisions for the defaults).

## 6. Our setup

- Clone `~/Develop/github.com/Mesh-LLM/.github`, workspaces in `.github.ws/`, fork
  `kleinbem/mesh-llm-dot-github`. The fork can't be called `.github`: `kleinbem/.github` holds
  the defaults for Martin's own repos.

## Review checklist

- Is every sentence true in a small plugin repo as well as in mesh-llm? (section 2)
- No AAIF, Linux Foundation or DCO claim, no invented contact, no placeholder in a ready PR (section 0)
- Do the security links reach a private form for a repo without private reporting? (section 2)
- Do the YAML values parse in full? (section 3)
