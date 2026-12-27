"""VCS discovery, ignore-rule parsing, and git/jj commit history reader.

Reports worst-first signals so an agent knows where to look during an architecture
or refactor pass:
  - hotspots:      long files that change frequently (commits * lines)
  - coupling:      file pairs that repeatedly change in the same commit
  - indentation:   deepest and mean indentation in spaces (complexity proxy)
  - without-tests: source files repeatedly changed in commits with no test file
  - all:           compact top-10 overview of all four reports

Works in both git repos and jj workspaces (including added .ws workspaces with
no .git directory). Respects .code-metricsignore (gitignore-style patterns).
"""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

LOCKFILES: frozenset[str] = frozenset({
    "Cargo.lock",
    "Gemfile.lock",
    "Pipfile.lock",
    "bun.lock",
    "bun.lockb",
    "composer.lock",
    "flake.lock",
    "go.sum",
    "npm-shrinkwrap.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "poetry.lock",
    "uv.lock",
    "yarn.lock",
})

NOT_SOURCE_EXTS: frozenset[str] = frozenset({
    ".adoc",
    ".cfg",
    ".conf",
    ".csv",
    ".env",
    ".gif",
    ".ico",
    ".ini",
    ".jpeg",
    ".jpg",
    ".json",
    ".json5",
    ".jsonc",
    ".lock",
    ".md",
    ".mdx",
    ".pdf",
    ".png",
    ".rst",
    ".svg",
    ".toml",
    ".txt",
    ".webp",
    ".xml",
    ".yaml",
    ".yml",
})

TEST_DIRS: frozenset[str] = frozenset({"tests", "test", "__tests__", "spec"})


@dataclass(frozen=True, slots=True)
class HotspotRow:
    path: str
    score: int
    commits: int
    lines: int


@dataclass(frozen=True, slots=True)
class CouplingRow:
    first: str
    second: str
    score: float
    shared: int
    only_first: int
    only_second: int


@dataclass(frozen=True, slots=True)
class IndentationRow:
    path: str
    max_spaces: int
    mean_spaces: float
    lines: int


@dataclass(frozen=True, slots=True)
class WithoutTestsRow:
    path: str
    untested_commits: int
    total_commits: int


@dataclass(frozen=True, slots=True)
class IgnoreRule:
    negated: bool
    dir_only: bool
    anchored: bool
    regex: re.Pattern[str]


def _run(cmd: Sequence[str], *, cwd: Path) -> str:
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        msg = proc.stderr.strip() or proc.stdout.strip() or f"command exited {proc.returncode}"
        raise RuntimeError(f"{' '.join(cmd)}: {msg}")
    return proc.stdout


def _probe(cmd: Sequence[str], start: Path) -> str | None:
    try:
        proc = subprocess.run(
            cmd,
            cwd=start,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
    except FileNotFoundError:
        return None
    return proc.stdout.strip() if proc.returncode == 0 else None


def _detect_repo(start: Path) -> tuple[str, Path]:
    """Return ('git' | 'jj', repo_root). Prefers git when .git is present for fast --since."""
    if (top := _probe(["git", "rev-parse", "--show-toplevel"], start)) is not None:
        return "git", Path(top)
    if (top := _probe(["jj", "--no-pager", "root"], start)) is not None:
        return "jj", Path(top)
    raise RuntimeError("Not inside a git or jj repository.")


def _glob_to_regex(pattern: str) -> str:
    """Convert a gitignore-style glob (single-segment * and recursive **) to regex."""
    out: list[str] = []
    i = 0
    n = len(pattern)
    while i < n:
        ch = pattern[i]
        if ch == "*":
            if i + 1 < n and pattern[i + 1] == "*":
                if i + 2 < n and pattern[i + 2] == "/":
                    out.append("(?:.*/)?")
                    i += 3
                else:
                    out.append(".*")
                    i += 2
            else:
                out.append("[^/]*")
                i += 1
        elif ch == "?":
            out.append("[^/]")
            i += 1
        elif ch == "[":
            end = pattern.find("]", i + 1)
            if end == -1:
                out.append(re.escape(ch))
                i += 1
            else:
                cls = pattern[i + 1 : end]
                if cls.startswith("!"):
                    cls = "^" + cls[1:]
                out.append(f"[{cls}]")
                i = end + 1
        else:
            out.append(re.escape(ch))
            i += 1
    return "".join(out)


def _load_ignore_rules(root: Path) -> list[IgnoreRule]:
    """Load root .code-metricsignore patterns using gitignore matching rules."""
    ignore_file = root / ".code-metricsignore"
    if not ignore_file.is_file():
        return []
    rules: list[IgnoreRule] = []
    for raw in ignore_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        negated = line.startswith("!")
        if negated:
            line = line[1:].strip()
        if not line:
            continue
        dir_only = line.endswith("/")
        body = line[:-1] if dir_only else line
        anchored = body.startswith("/") or "/" in body
        body = body.lstrip("/")
        if not body:
            continue
        pat_re = _glob_to_regex(body)
        if anchored:
            # Match the path itself or (for directories / non-dir-only names) descendants.
            full = f"^{pat_re}/" if dir_only else f"^{pat_re}(?:/|$)"
        else:
            full = f"(?:^|/){pat_re}/" if dir_only else f"(?:^|/){pat_re}(?:/|$)"
        rules.append(
            IgnoreRule(
                negated=negated,
                dir_only=dir_only,
                anchored=anchored,
                regex=re.compile(full),
            )
        )
    return rules


def _matches_ignore(rel_path: str, rules: Sequence[IgnoreRule]) -> bool:
    ignored = False
    for rule in rules:
        if rule.regex.search(rel_path):
            ignored = not rule.negated
    return ignored


def _is_binary(path: Path) -> bool:
    try:
        with path.open("rb") as fh:
            chunk = fh.read(8192)
    except OSError:
        return True
    return b"\x00" in chunk


def _list_tracked_files(vcs: str, root: Path, prefix: str | None) -> list[str]:
    if vcs == "git":
        cmd = ["git", "-c", "core.quotepath=off", "ls-files", "-z"]
        if prefix:
            cmd.extend(["--", prefix])
        out = _run(cmd, cwd=root)
        raw_paths = [p for p in out.split("\0") if p]
    else:
        cmd = ["jj", "--no-pager", "file", "list"]
        if prefix:
            cmd.append(prefix)
        out = _run(cmd, cwd=root)
        raw_paths = [line for line in out.splitlines() if line]

    files: list[str] = []
    for rel in raw_paths:
        if Path(rel).name in LOCKFILES:
            continue
        full = root / rel
        if full.is_file() and not _is_binary(full):
            files.append(rel)
    return files


def _parse_jj_summary_paths(line: str) -> list[str]:
    if len(line) < 3 or line[1] != " ":
        return []
    status = line[0]
    body = line[2:]
    if status == "R" and " => " in body:
        brace_match = re.search(r"\{([^{}]*) => ([^{}]*)\}", body)
        if brace_match is not None:
            pre = body[: brace_match.start()]
            post = body[brace_match.end() :]
            old_part, new_part = brace_match.group(1), brace_match.group(2)
            old_path = re.sub(r"/{2,}", "/", f"{pre}{old_part}{post}").strip("/")
            new_path = re.sub(r"/{2,}", "/", f"{pre}{new_part}{post}").strip("/")
            return [p for p in (old_path, new_path) if p]
        old_p, new_p = body.split(" => ", 1)
        return [old_p, new_p]
    return [body]


def _read_commits(
    vcs: str,
    root: Path,
    *,
    since: str,
    limit: int,
) -> list[list[str]]:
    """Return list of commits, each as a unique list of changed repo-relative paths."""
    commits: list[list[str]] = []
    if vcs == "git":
        # -z puts NUL after each filename and between commit marker and files.
        out = _run(
            [
                "git",
                "-c",
                "core.quotepath=off",
                "log",
                "-z",
                f"--since={since}",
                f"--max-count={limit}",
                "--no-merges",
                "--name-only",
                "--pretty=format:===COMMIT===",
            ],
            cwd=root,
        )
        current: set[str] | None = None
        for token in out.split("\0"):
            if not token:
                continue
            # git log -z separates the commit format line from the first path with '\n'
            # (or emits '\n===COMMIT===' for subsequent commits).
            if "===COMMIT===" in token:
                parts = token.split("===COMMIT===")
                if parts[0]:
                    lead = parts[0].strip("\n")
                    if current is not None and lead and Path(lead).name not in LOCKFILES:
                        current.add(lead)
                for chunk in parts[1:]:
                    if current:
                        commits.append(sorted(current))
                    current = set()
                    tail = chunk.lstrip("\n")
                    if tail and Path(tail).name not in LOCKFILES:
                        current.add(tail)
            elif current is not None and Path(token).name not in LOCKFILES:
                current.add(token)
        if current:
            commits.append(sorted(current))
        return commits

    revset = f"ancestors(@) & ~merges() & committer_date(after:{json.dumps(since)})"
    out = _run(
        [
            "jj",
            "--no-pager",
            "log",
            "--no-graph",
            "--limit",
            str(limit),
            "-r",
            revset,
            "--summary",
            "-T",
            '"===COMMIT===\n"',
        ],
        cwd=root,
    )
    current = None
    for line in out.splitlines():
        if line == "===COMMIT===":
            if current:
                commits.append(sorted(current))
            current = set()
        elif current is not None:
            for rel in _parse_jj_summary_paths(line):
                if rel and Path(rel).name not in LOCKFILES:
                    current.add(rel)
    if current:
        commits.append(sorted(current))
    return commits


