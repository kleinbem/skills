#!/usr/bin/env python3
"""Language-agnostic codebase metrics for architectural review.

Computes four signals over a git or jj repository (no third-party deps):
  1. hotspots      — lines of code x recent commit count (code churn)
  2. coupling      — files frequently changed together across commits
  3. indentation   — max and mean leading indentation depth (nesting proxy)
  4. without-tests — source files repeatedly changed in commits with no test file

Excludes lockfiles and binary files, plus any glob patterns in a repo-root
`.code-metricsignore` file (one pattern per line, `#` comments).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from code_metrics_lib.analyze import (  # noqa: E402  # sys.path adjusted for sibling code_metrics_lib
    CouplingRow,
    HotspotRow,
    IndentationRow,
    WithoutTestsRow,
    compute_coupling,
    compute_hotspots,
    compute_indentation,
    compute_without_tests,
)
from code_metrics_lib.vcs import (  # noqa: E402  # sys.path adjusted for sibling code_metrics_lib
    _detect_repo,
    _list_tracked_files,
    _load_ignore_rules,
    _matches_ignore,
    _read_commits,
)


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
    common.add_argument(
        "--top",
        type=int,
        default=None,
        help="Max rows to show (default: 20, or 10 for 'all')",
    )
    common.add_argument("--since", default="1 year ago", help="History window (default: '1 year ago')")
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

    top_default = 10 if args.command == "all" else 20
    top = top_default if args.top is None else args.top

    if args.command == "hotspots":
        rows = compute_hotspots(root, eligible, commits, top=top)
        if args.as_json:
            print(json.dumps([asdict(r) for r in rows], indent=2))
        else:
            _print_hotspots(rows)
        return 0

    if args.command == "coupling":
        rows = compute_coupling(
            eligible,
            commits,
            top=top,
            min_shared=args.min_shared,
            max_files=args.max_files,
        )
        if args.as_json:
            print(json.dumps([asdict(r) for r in rows], indent=2))
        else:
            _print_coupling(rows)
        return 0

    if args.command == "indentation":
        rows = compute_indentation(root, eligible, top=top)
        if args.as_json:
            print(json.dumps([asdict(r) for r in rows], indent=2))
        else:
            _print_indentation(rows)
        return 0

    if args.command == "without-tests":
        rows = compute_without_tests(
            eligible,
            commits,
            top=top,
            test_patterns=args.tests,
        )
        if args.as_json:
            print(json.dumps([asdict(r) for r in rows], indent=2))
        else:
            _print_without_tests(rows)
        return 0

    if args.command == "all":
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
