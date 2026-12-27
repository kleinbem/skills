"""Pure code-metric calculators (hotspots, temporal coupling, indentation, untested files)."""

from __future__ import annotations

import fnmatch
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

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


def _is_test_file(rel_path: str, custom_patterns: Sequence[str]) -> bool:
    if custom_patterns:
        name = Path(rel_path).name
        for pat in custom_patterns:
            if pat.endswith("/"):
                prefix = pat.strip("/")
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


