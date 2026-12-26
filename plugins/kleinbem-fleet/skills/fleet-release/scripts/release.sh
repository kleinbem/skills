#!/usr/bin/env bash
# Deterministic release helper for kleinbem repositories (adapted from
# ArjanCodes/agent-baseline release.sh, MIT). Supports signed annotated tags,
# optional moving major tags (e.g. v1 for GitHub Actions), and oauth-free pushes.
#
# Usage:
#   release.sh prs [--base <branch>] [--repo <owner/repo>]
#   release.sh tag <X.Y.Z> [--base <branch>] [--repo <owner/repo>]
#                  [--workflow <file>] [--major-tag vN] [--no-changelog]
#   release.sh undo <X.Y.Z> [--repo <owner/repo>]
#
# Environment:
#   RELEASE_WAIT   Poll iterations for CI / workflow startup (default: 12 / 30)
#   RELEASE_UNSIGNED=1  Allow unsigned annotated tag (for hermetic tests only)
set -euo pipefail

if [ "$#" -lt 1 ]; then
  sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'
  exit 2
fi

cmd=$1
shift

case "$cmd" in
  -h|--help)
    sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'
    exit 0
    ;;
  prs|tag|undo) ;;
  *)
    echo "Unknown subcommand: $cmd (expected prs, tag, or undo)" >&2
    exit 2
    ;;
esac

version=""
if [ "$cmd" = "tag" ] || [ "$cmd" = "undo" ]; then
  [ "$#" -ge 1 ] || { echo "Missing version <X.Y.Z> for $cmd" >&2; exit 2; }
  version=$1
  shift
fi

base="main"
repo=""
workflow=""
major_tag=""
require_changelog=1

while [ "$#" -gt 0 ]; do
  case "$1" in
    --base)
      [ "$#" -ge 2 ] || { echo "Missing value for --base" >&2; exit 2; }
      base=$2
      shift 2
      ;;
    --repo)
      [ "$#" -ge 2 ] || { echo "Missing value for --repo" >&2; exit 2; }
      repo=$2
      shift 2
      ;;
    --workflow)
      [ "$#" -ge 2 ] || { echo "Missing value for --workflow" >&2; exit 2; }
      workflow=$2
      shift 2
      ;;
    --major-tag)
      [ "$#" -ge 2 ] || { echo "Missing value for --major-tag" >&2; exit 2; }
      major_tag=$2
      shift 2
      ;;
    --no-changelog)
      require_changelog=0
      shift
      ;;
    -h|--help)
      sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

version_ok() {
  printf '%s\n' "$1" | grep -qE '^[0-9]+\.[0-9]+\.[0-9]+$' || {
    echo "Version must be X.Y.Z without a leading v: $1" >&2
    exit 2
  }
}

git_push_oauth_free() {
  GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=/bin/false SSH_ASKPASS=/bin/false \
    GIT_CONFIG_COUNT=2 \
    GIT_CONFIG_KEY_0=credential.helper GIT_CONFIG_VALUE_0='' \
    GIT_CONFIG_KEY_1=credential.helper GIT_CONFIG_VALUE_1='!gh auth git-credential' \
    git push "$@"
}

detect_repo() {
  if [ -n "$repo" ]; then
    return
  fi
  remote_url=$(git remote get-url origin 2>/dev/null || true)
  if [ -n "$remote_url" ]; then
    repo=$(printf '%s\n' "$remote_url" | sed -E 's/\.git$//; s#^.*[:/]([^/:]+/[^/]+)$#\1#')
  fi
  if ! printf '%s\n' "$repo" | grep -qE '^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$'; then
    echo "Could not determine valid owner/repo (pass --repo <owner/repo>)." >&2
    exit 2
  fi
}

changelog_path() {
  local repo_root
  repo_root=$(git rev-parse --show-toplevel 2>/dev/null || pwd)
  printf '%s/CHANGELOG.md\n' "$repo_root"
}

check_changelog_header() {
  local ver=$1
  local changelog
  changelog=$(changelog_path)
  [ -f "$changelog" ] || {
    echo "CHANGELOG.md not found at $changelog (pass --no-changelog if this repo does not maintain one)." >&2
    exit 1
  }
  local top escaped
  top=$(grep -m 1 '^## ' "$changelog" || true)
  escaped=$(printf '%s' "$ver" | sed 's/\./\\./g')
  if ! printf '%s\n' "$top" | grep -qE "^## (v)?${escaped}( — | - | \()([0-9]{4}-[0-9]{2}-[0-9]{2}|[0-9]{1,2} [A-Z][a-z]+ [0-9]{4})\)?$"; then
    echo "Top section of CHANGELOG.md must start with \"## $ver — YYYY-MM-DD\" (or \"## $ver — DD Month YYYY\"), got: ${top:-<none>}" >&2
    exit 1
  fi
}

ready() {
  git rev-parse --is-inside-work-tree >/dev/null 2>&1 || {
    echo "release.sh must run inside a git checkout (colocated jj repos work)." >&2
    exit 2
  }
  if [ -n "$(git status --porcelain)" ]; then
    echo "Working tree has uncommitted changes." >&2
    exit 1
  fi
  git fetch -q origin "$base" --tags || {
    echo "Failed to fetch origin/$base." >&2
    exit 1
  }
  local head_sha origin_sha
  head_sha=$(git rev-parse HEAD)
  origin_sha=$(git rev-parse "origin/$base")
  if [ "$head_sha" != "$origin_sha" ]; then
    echo "HEAD (${head_sha:0:8}) does not match origin/$base (${origin_sha:0:8}). Update before releasing." >&2
    exit 1
  fi

  local tries=0 max_tries=${RELEASE_WAIT:-12} runs=""
  until runs=$(gh run list -R "$repo" --branch "$base" --commit "$head_sha" --json databaseId --jq '.[].databaseId') &&
    [ -n "$runs" ] || [ "$tries" -ge "$max_tries" ]; do
    sleep 5
    tries=$((tries + 1))
  done
  if [ -z "$runs" ]; then
    echo "No CI run found on $base at ${head_sha:0:8}; checking latest run on $base." >&2
    runs=$(gh run list -R "$repo" --branch "$base" --limit 1 --json databaseId --jq '.[].databaseId')
  fi
  while IFS= read -r run; do
    [ -n "$run" ] || continue
    gh run watch "$run" -R "$repo" --exit-status >/dev/null || {
      echo "CI run $run on $base failed: fix before releasing." >&2
      exit 1
    }
  done <<< "$runs"
}

command -v git >/dev/null 2>&1 || { echo "git is required." >&2; exit 2; }
command -v gh >/dev/null 2>&1 || { echo "gh CLI is required." >&2; exit 2; }
command -v jq >/dev/null 2>&1 || { echo "jq is required." >&2; exit 2; }

detect_repo

case "$cmd" in
  prs)
    ready
    last=$(git describe --tags --abbrev=0 --match 'v[0-9]*' 2>/dev/null || true)
    if [ -z "$last" ]; then
      echo "No release tag yet. Merged PRs on $base:"
      gh pr list -R "$repo" --state merged --base "$base" --limit 500 --json number,title,body
      exit 0
    fi
    echo "Last release: $last"
    since=$(git log -1 --format=%cI "$last")
    at=$(git rev-list -n 1 "$last")
    gh pr list -R "$repo" --state merged --base "$base" --limit 500 --search "merged:>$since" \
      --json number,title,body,mergeCommit |
      jq --arg at "$at" '[.[] | select(.mergeCommit.oid != $at) | del(.mergeCommit)]'
    ;;

  tag)
    version_ok "$version"
    if [ -n "$major_tag" ]; then
      major_num=${version%%.*}
      if [ "$major_tag" != "v$major_num" ]; then
        echo "--major-tag ($major_tag) must match version major (v$major_num)." >&2
        exit 2
      fi
    fi
    if [ "$require_changelog" -eq 1 ]; then
      check_changelog_header "$version"
    fi
    ready

    if git rev-parse -q --verify "refs/tags/v$version" >/dev/null 2>&1; then
      echo "Tag v$version already exists." >&2
      exit 1
    fi

    if [ "${RELEASE_UNSIGNED:-0}" = "1" ]; then
      git tag -a "v$version" -m "Release v$version"
    else
      git tag -s "v$version" -m "Release v$version"
    fi

    pushed=$(($(date -u +%s) - 30))
    git_push_oauth_free -q origin "refs/tags/v$version"
    echo "Pushed tag v$version"

    if [ -n "$major_tag" ]; then
      git tag -f "$major_tag" "v$version^{}"
      git_push_oauth_free -q --force origin "refs/tags/$major_tag"
      echo "Updated moving major tag $major_tag -> v$version"
    fi

    if [ -n "$workflow" ]; then
      sha=$(git rev-parse HEAD)
      tries=0
      max_tries=${RELEASE_WAIT:-30}
      run=""
      until run=$(gh run list -R "$repo" --workflow "$workflow" --limit 5 --json databaseId,headSha,createdAt \
        --jq "first(.[] | select(.headSha == \"$sha\" and (.createdAt | fromdateiso8601) >= $pushed) | .databaseId) // empty") && [ -n "$run" ] || [ "$tries" -ge "$max_tries" ]; do
        sleep 2
        tries=$((tries + 1))
      done
      [ -n "$run" ] || { echo "$workflow did not start for v$version." >&2; exit 1; }
      gh run watch "$run" -R "$repo" --exit-status >/dev/null || {
        echo "$workflow failed: see run $run." >&2
        exit 1
      }
      if [ "$(gh release view "v$version" -R "$repo" --json isDraft --jq .isDraft)" = "true" ]; then
        echo "Release v$version is still a draft." >&2
        exit 1
      fi
      if [ "$require_changelog" -eq 1 ]; then
        changelog=$(changelog_path)
        first=$(sed -n '/^## /,$p' "$changelog" | sed -n '2,$p' | grep -m 1 -v '^[[:space:]]*$' || true)
        if [ -n "$first" ] && ! gh release view "v$version" -R "$repo" --json body --jq .body | grep -qF -- "$first"; then
          echo "Release v$version body does not contain changelog entry: $first" >&2
          exit 1
        fi
      fi
      echo "Released v$version. Assets:"
      gh release view "v$version" -R "$repo" --json assets --jq '.assets[].name'
    fi
    ;;

  undo)
    version_ok "$version"
    if gh release view "v$version" -R "$repo" >/dev/null 2>&1; then
      gh release delete "v$version" -R "$repo" --yes
    fi
    git_push_oauth_free -q origin ":refs/tags/v$version" || true
    git tag -d "v$version" 2>/dev/null || true
    echo "Removed tag and release v$version"
    ;;
esac
