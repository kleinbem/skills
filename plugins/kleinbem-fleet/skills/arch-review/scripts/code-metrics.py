#!/usr/bin/env python3
"""Read-only git/jj code-quality scout (adapted from ArjanCodes/agent-baseline, MIT).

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

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from itertools import combinations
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


def _detect_repo(start: Path) -> tuple[str, Path]:
    """Return ('git' | 'jj', repo_root). Prefers git when .git is present for fast --since."""
    git_probe = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=start,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if git_probe.returncode == 0:
        return "git", Path(git_probe.stdout.strip())

    jj_probe = subprocess.run(
        ["jj", "--no-pager", "root"],
        cwd=start,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if jj_probe.returncode == 0:
        return "jj", Path(jj_probe.stdout.strip())

    raise RuntimeError("Not inside a git or jj repository.")


def _load_ignore_rules(root: Path) -> list[tuple[bool, str]]:
    """Load root .code-metricsignore patterns as (is_negated, pattern)."""
    ignore_file = root / ".code-metricsignore"
    if not ignore_file.is_file():
        return []
    rules: list[tuple[bool, str]] = []
    for raw in ignore_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        negated = line.startswith("!")
        if negated:
            line = line[1:].strip()
        if line:
            rules.append((negated, line))
    return rules


def _matches_ignore(rel_path: str, rules: Sequence[tuple[bool, str]]) -> bool:
    ignored = False
    name = Path(rel_path).name
    for negated, pat in rules:
        matched = False
        if pat.endswith("/"):
            anchored = pat.startswith("/")
            prefix = pat.strip("/")
            matched = (
                rel_path.startswith(f"{prefix}/")
                if anchored
                else (rel_path.startswith(f"{prefix}/") or f"/{prefix}/" in rel_path)
            )
        elif "/" in pat:
            matched = fnmatch.fnmatch(rel_path, pat.lstrip("/"))
        else:
            matched = fnmatch.fnmatch(name, pat) or fnmatch.fnmatch(rel_path, pat)
        if matched:
            ignored = not negated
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
        cmd = ["git", "ls-files"]
        if prefix:
            cmd.extend(["--", prefix])
        out = _run(cmd, cwd=root)
    else:
        cmd = ["jj", "--no-pager", "file", "list"]
        if prefix:
            cmd.append(prefix)
        out = _run(cmd, cwd=root)
    files: list[str] = []
    for line in out.splitlines():
        rel = line.strip()
        if not rel:
            continue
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
    body = line[2:].strip()
    if status == "R" and " => " in body:
        brace_match = re.search(r"\{([^{}]*) => ([^{}]*)\}", body)
        if brace_match is not None:
            pre = body[: brace_match.start()]
            post = body[brace_match.end() :]
            old_part, new_part = brace_match.group(1), brace_match.group(2)
            return [f"{pre}{old_part}{post}", f"{pre}{new_part}{post}"]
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
        out = _run(
            [
                "git",
                "log",
                f"--since={since}",
                f"--max-count={limit}",
                "--no-merges",
                "--name-only",
                "--pretty=format:===COMMIT===",
            ],
            cwd=root,
        )
        current: set[str] | None = None
        for line in out.splitlines():
            if line == "===COMMIT===":
                if current:
                    commits.append(sorted(current))
                current = set()
            elif current is not None:
                rel = line.strip()
                if rel and Path(rel).name not in LOCKFILES:
                    current.add(rel)
        if current:
            commits.append(sorted(current))
        return commits

    out = _run(
        [
            "jj",
            "--no-pager",
            "log",
            "--no-graph",
            "-r",
            f"ancestors(@, {limit})",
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


def _is_test_file(rel_path: str, custom_patterns: Sequence[str]) -> bool:
    if custom_patterns:
        name = Path(rel_path).name
        for pat in custom_patterns:
            if pat.endswith("/"):
                prefix = pat.rstrip("/")
                if rel_path.startswith(f"{prefix}/") or f"/{prefix}/" in rel_path:
                    return True
            elif fnmatch.fnmatch(rel_path, pat) or fnmatch.fnmatch(name, pat):
                return True
        return False

    p = Path(rel_path)
    if any(part in TEST_DIRS for part in p.parts[:-1]):
        return True
    name = p.name
    stem = p.stem
    return name.startswith(("test_", "tests.")) or stem.endswith(
        ("_test", ".test", ".spec", "_spec")
    )


def _is_source_file(rel_path: str, custom_test_patterns: Sequence[str]) -> bool:
    if _is_test_file(rel_path, custom_test_patterns):
        return False
    p = Path(rel_path)
    if p.name.startswith(".") or not p.suffix:
        return False
    return p.suffix.lower() not in NOT_SOURCE_EXTS


def compute_hotspots(
    root: Path,
    eligible: Sequence[str],
    commits: Sequence[Sequence[str]],
    *,
    top: int,
) -> list[HotspotRow]:
    eligible_set = set(eligible)
    churn: Counter[str] = Counter()
    for files in commits:
        for rel in files:
            if rel in eligible_set:
                churn[rel] += 1

    rows: list[HotspotRow] = []
    for rel, count in churn.items():
        try:
            text = (root / rel).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        lines = len(text.splitlines())
        rows.append(HotspotRow(path=rel, score=count * lines, commits=count, lines=lines))
    rows.sort(key=lambda r: (-r.score, -r.commits, r.path))
    return rows[:top]


def compute_coupling(
    eligible: Sequence[str],
    commits: Sequence[Sequence[str]],
    *,
    top: int,
    min_shared: int,
    max_files: int,
) -> list[CouplingRow]:
    eligible_set = set(eligible)
    file_commits: Counter[str] = Counter()
    pair_shared: Counter[tuple[str, str]] = Counter()

    for files in commits:
        if len(files) > max_files:
            continue
        kept = sorted(f for f in files if f in eligible_set)
        for f in kept:
            file_commits[f] += 1
        for a, b in combinations(kept, 2):
            pair_shared[(a, b)] += 1

    rows: list[CouplingRow] = []
    for (a, b), shared in pair_shared.items():
        if shared < min_shared:
            continue
        union = file_commits[a] + file_commits[b] - shared
        score = shared * (shared / union) if union > 0 else 0.0
        rows.append(
            CouplingRow(
                first=a,
                second=b,
                score=round(score, 2),
                shared=shared,
                only_first=file_commits[a] - shared,
                only_second=file_commits[b] - shared,
            )
        )
    rows.sort(key=lambda r: (-r.score, -r.shared, r.first, r.second))
    return rows[:top]


def compute_indentation(root: Path, eligible: Sequence[str], *, top: int) -> list[IndentationRow]:
    rows: list[IndentationRow] = []
    for rel in eligible:
        try:
            text = (root / rel).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        depths: list[int] = []
        for line in text.splitlines():
            if not line.strip():
                continue
            spaces = 0
            for ch in line:
                if ch == " ":
                    spaces += 1
                elif ch == "\t":
                    spaces += 4
                else:
                    break
            depths.append(spaces)
        if not depths:
            continue
        rows.append(
            IndentationRow(
                path=rel,
                max_spaces=max(depths),
                mean_spaces=round(sum(depths) / len(depths), 2),
                lines=len(depths),
            )
        )
    rows.sort(key=lambda r: (-r.max_spaces, -r.mean_spaces, r.path))
    return rows[:top]


def compute_without_tests(
    eligible: Sequence[str],
    commits: Sequence[Sequence[str]],
    *,
    top: int,
    test_patterns: Sequence[str],
) -> list[WithoutTestsRow]:
    eligible_set = set(eligible)
    total: Counter[str] = Counter()
    untested: Counter[str] = Counter()

    for files in commits:
        has_test = any(_is_test_file(f, test_patterns) for f in files)
        for rel in files:
            if rel not in eligible_set or not _is_source_file(rel, test_patterns):
                continue
            total[rel] += 1
            if not has_test:
                untested[rel] += 1

    rows = [
        WithoutTestsRow(path=rel, untested_commits=count, total_commits=total[rel])
        for rel, count in untested.items()
        if count > 0
    ]
    rows.sort(key=lambda r: (-r.untested_commits, -r.total_commits, r.path))
    return rows[:top]


def _print_hotspots(rows: Sequence[HotspotRow]) -> None:
    print("== hotspots (commits x lines)")
    if not rows:
        print("  (none)")
        return
    print(f"  {'score':>8}  {'commits':>7}  {'lines':>6}  path")
    for r in rows:
        print(f"  {r.score:>8}  {r.commits:>7}  {r.lines:>6}  {r.path}")


def _print_coupling(rows: Sequence[CouplingRow]) -> None:
    print("== coupling (temporal co-change)")
    if not rows:
        print("  (none)")
        return
    print(f"  {'score':>6}  {'shared':>6}  {'onlyA':>5}  {'onlyB':>5}  pair")
    for r in rows:
        print(f"  {r.score:>6.2f}  {r.shared:>6}  {r.only_first:>5}  {r.only_second:>5}  {r.first}  <->  {r.second}")


def _print_indentation(rows: Sequence[IndentationRow]) -> None:
    print("== indentation (spaces: max / mean)")
    if not rows:
        print("  (none)")
        return
    print(f"  {'max':>4}  {'mean':>6}  {'lines':>6}  path")
    for r in rows:
        print(f"  {r.max_spaces:>4}  {r.mean_spaces:>6.2f}  {r.lines:>6}  {r.path}")


def _print_without_tests(rows: Sequence[WithoutTestsRow]) -> None:
    print("== without-tests (commits without a test file)")
    if not rows:
        print("  (none)")
        return
    print(f"  {'untested':>8}  {'total':>5}  path")
    for r in rows:
        print(f"  {r.untested_commits:>8}  {r.total_commits:>5}  {r.path}")


def _build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--top", type=int, default=20, help="Max rows to show (default: 20)")
    common.add_argument("--since", default="1 year ago", help="Git log --since window (default: '1 year ago')")
    common.add_argument("--limit", type=int, default=500, help="Max commits to inspect (default: 500)")
    common.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    common.add_argument("path", nargs="?", default=None, help="Optional subdirectory prefix")

    parser = argparse.ArgumentParser(
        prog="code-metrics.py",
        description="Read-only git/jj code-quality scout (hotspots, coupling, indentation, without-tests).",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("hotspots", parents=[common], help="Long files that change frequently")
    c_p = sub.add_parser("coupling", parents=[common], help="File pairs that change together")
    c_p.add_argument("--min-shared", type=int, default=3, help="Min shared commits (default: 3)")
    c_p.add_argument("--max-files", type=int, default=30, help="Skip commits touching more files (default: 30)")
    sub.add_parser("indentation", parents=[common], help="Deepest indentation per file")
    w_p = sub.add_parser("without-tests", parents=[common], help="Source files changed without tests")
    w_p.add_argument("--tests", action="append", default=[], help="Custom test path glob (repeatable)")
    a_p = sub.add_parser("all", parents=[common], help="Compact overview of all four reports")
    a_p.add_argument("--min-shared", type=int, default=3, help="Min shared commits for coupling")
    a_p.add_argument("--max-files", type=int, default=30, help="Max files per commit for coupling")
    a_p.add_argument("--tests", action="append", default=[], help="Custom test path glob (repeatable)")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        vcs, root = _detect_repo(Path.cwd())
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    prefix: str | None = args.path
    if prefix:
        prefix = prefix.strip("/") or None

    rules = _load_ignore_rules(root)
    try:
        tracked = _list_tracked_files(vcs, root, prefix)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    eligible = [rel for rel in tracked if not _matches_ignore(rel, rules)]

    commits: list[list[str]] = []
    if args.command != "indentation":
        try:
            commits = _read_commits(vcs, root, since=args.since, limit=args.limit)
        except RuntimeError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    if args.command == "hotspots":
        rows = compute_hotspots(root, eligible, commits, top=args.top)
        if args.as_json:
            print(json.dumps([asdict(r) for r in rows], indent=2))
        else:
            _print_hotspots(rows)
        return 0

    if args.command == "coupling":
        rows = compute_coupling(
            eligible,
            commits,
            top=args.top,
            min_shared=args.min_shared,
            max_files=args.max_files,
        )
        if args.as_json:
            print(json.dumps([asdict(r) for r in rows], indent=2))
        else:
            _print_coupling(rows)
        return 0

    if args.command == "indentation":
        rows = compute_indentation(root, eligible, top=args.top)
        if args.as_json:
            print(json.dumps([asdict(r) for r in rows], indent=2))
        else:
            _print_indentation(rows)
        return 0

    if args.command == "without-tests":
        rows = compute_without_tests(
            eligible,
            commits,
            top=args.top,
            test_patterns=args.tests,
        )
        if args.as_json:
            print(json.dumps([asdict(r) for r in rows], indent=2))
        else:
            _print_without_tests(rows)
        return 0

    if args.command == "all":
        top = min(args.top, 10) if args.top == 20 else args.top
        h_rows = compute_hotspots(root, eligible, commits, top=top)
        c_rows = compute_coupling(
            eligible,
            commits,
            top=top,
            min_shared=args.min_shared,
            max_files=args.max_files,
        )
        i_rows = compute_indentation(root, eligible, top=top)
        w_rows = compute_without_tests(
            eligible,
            commits,
            top=top,
            test_patterns=args.tests,
        )
        if args.as_json:
            print(
                json.dumps(
                    {
                        "hotspots": [asdict(r) for r in h_rows],
                        "coupling": [asdict(r) for r in c_rows],
                        "indentation": [asdict(r) for r in i_rows],
                        "without_tests": [asdict(r) for r in w_rows],
                    },
                    indent=2,
                )
            )
        else:
            _print_hotspots(h_rows)
            print()
            _print_coupling(c_rows)
            print()
            _print_indentation(i_rows)
            print()
            _print_without_tests(w_rows)
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
