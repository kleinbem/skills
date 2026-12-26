#!/usr/bin/env python3
"""Verify file paths, symbol names, and Mermaid blocks in architecture docs.

Adapted from ArjanCodes/agent-baseline check-names.sh (MIT) for both jj
workspaces (including .ws workspaces without .git) and plain git repos.

Checks:
  1. Backticked repo-local paths (first segment is a tracked top-level dir)
     must resolve to a tracked file or directory.
  2. Backticked code-like identifier tokens (CamelCase, snake_case, or
     function calls like `foo_bar()`) must appear as a whole word in at least
     one tracked file outside the document itself.
  3. Mermaid fenced code blocks are checked for common syntax pitfalls (HTML
     tags in labels, unquoted brackets/parentheses in labels) and optionally
     validated with `mmdc` when `--mermaid` is passed.

Usage:
  check-arch-names.py [doc_path] [--mermaid] [--ignore <file>]

Exit codes:
  0  All referenced paths, symbols, and Mermaid checks passed
  1  One or more missing paths, missing symbols, or Mermaid errors found
  2  Usage, missing doc, or VCS error
"""

from __future__ import annotations

import argparse
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterable
from pathlib import Path

FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
HTML_COMMENT_RE = re.compile(r"<!--[\s\S]*?-->")
INLINE_CODE_RE = re.compile(r"(?<!`)(`+)(?!`)([^\n]+?)(?<!`)\1(?!`)")
PATH_TOKEN_RE = re.compile(
    r"^(?:\./)?[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+/?(?:(?::\d+(?::\d+)?)|(?:#L\d+(?:-L\d+)?))?$"
)
LINE_SUFFIX_RE = re.compile(r"(?::\d+(?::\d+)?|#L\d+(?:-L\d+)?)$")
PLACEHOLDER_RE = re.compile(r"[<>{}$*?]")

# Code-like symbol: CamelCase (e.g. WorkerCoordinator), snake_case with >=2
# segments (e.g. with_api_key_auth), or explicit call syntax (e.g. serve()).
CAMEL_RE = re.compile(r"^[A-Z][a-z0-9]+(?:[A-Z][A-Za-z0-9]*)+$")
SNAKE_RE = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)+$")
FUNC_CALL_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\(\)$")
MERMAID_HTML_RE = re.compile(r"<(?:br|b|i|span|div|code)\b", re.IGNORECASE)
MERMAID_UNQUOTED_LABEL_RE = re.compile(r'\b[A-Za-z0-9_-]+\[[^"\]\n]*[()][^"\]\n]*\]')

MAX_SCAN_BYTES = 1_000_000


def detect_repo_root_and_files(cwd: Path) -> tuple[Path, list[str]]:
    """Return `(repo_root, tracked_posix_paths)` via jj or git."""
    if shutil.which("jj"):
        jj_root = subprocess.run(
            ["jj", "--no-pager", "root"],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )
        if jj_root.returncode == 0 and jj_root.stdout.strip():
            root = Path(jj_root.stdout.strip())
            fl = subprocess.run(
                ["jj", "--no-pager", "file", "list"],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
            )
            if fl.returncode != 0:
                raise RuntimeError(f"jj file list failed: {fl.stderr.strip()}")
            return root, [line for line in fl.stdout.splitlines() if line]

    if shutil.which("git"):
        git_root = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )
        if git_root.returncode == 0 and git_root.stdout.strip():
            root = Path(git_root.stdout.strip())
            fl = subprocess.run(
                ["git", "ls-files", "-z"],
                cwd=root,
                capture_output=True,
                check=False,
            )
            if fl.returncode != 0:
                raise RuntimeError("git ls-files failed")
            raw = fl.stdout.decode("utf-8", errors="surrogateescape")
            return root, [entry for entry in raw.split("\0") if entry]

    raise RuntimeError("Not inside a jj or git repository.")


def build_repo_index(tracked: Iterable[str]) -> tuple[set[str], set[str], set[str]]:
    files: set[str] = set()
    dirs: set[str] = set()
    top_dirs: set[str] = set()
    for p in tracked:
        norm = p.strip("/")
        if not norm:
            continue
        files.add(norm)
        parts = norm.split("/")
        if len(parts) > 1:
            top_dirs.add(parts[0])
            for idx in range(1, len(parts)):
                dirs.add("/".join(parts[:idx]))
    return files, dirs, top_dirs


def load_ignores(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return set()
    result: set[str] = set()
    for raw in lines:
        entry = raw.strip()
        if not entry or entry.startswith("#"):
            continue
        result.add(entry.removeprefix("./").strip("/"))
    return result


def split_prose_and_mermaid(text: str) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    """Return `(prose_lines, mermaid_blocks)` with 1-based starting line numbers."""
    prose_raw: list[str] = []
    mermaid_blocks: list[tuple[int, str]] = []
    in_fence_char: str | None = None
    in_fence_len = 0
    in_mermaid = False
    mermaid_start = 0
    mermaid_buf: list[str] = []

    for lineno, line in enumerate(text.splitlines(), start=1):
        fence = FENCE_RE.match(line)
        if fence:
            marker = fence.group(1)
            rest = fence.group(2)
            if in_fence_char is None:
                if marker[0] == "`" and "`" in rest:
                    prose_raw.append(line)
                    continue
                in_fence_char = marker[0]
                in_fence_len = len(marker)
                in_mermaid = rest.strip().lower().startswith("mermaid")
                if in_mermaid:
                    mermaid_start = lineno + 1
                    mermaid_buf = []
                prose_raw.append("")
                continue
            if (
                marker[0] == in_fence_char
                and len(marker) >= in_fence_len
                and not rest.strip()
            ):
                if in_mermaid:
                    mermaid_blocks.append((mermaid_start, "\n".join(mermaid_buf)))
                in_fence_char = None
                in_fence_len = 0
                in_mermaid = False
                prose_raw.append("")
                continue
        if in_fence_char is not None:
            if in_mermaid:
                mermaid_buf.append(line)
            prose_raw.append("")
        else:
            prose_raw.append(line)

    def _keep_newlines(match: re.Match[str]) -> str:
        return "\n" * match.group(0).count("\n")

    cleaned = HTML_COMMENT_RE.sub(_keep_newlines, "\n".join(prose_raw))
    prose_lines = [
        (idx, line)
        for idx, line in enumerate(cleaned.splitlines(), start=1)
        if line
    ]
    return prose_lines, mermaid_blocks


def extract_symbol_candidate(token: str) -> str | None:
    """Return a code-like symbol name to verify, or None if not a symbol token."""
    cleaned = token.strip()
    if not cleaned or "/" in cleaned or " " in cleaned or cleaned.startswith("-"):
        return None
    call = FUNC_CALL_RE.match(cleaned)
    if call:
        return call.group(1)
    if CAMEL_RE.match(cleaned) or SNAKE_RE.match(cleaned):
        return cleaned
    return None


def collect_repo_words(root: Path, tracked: Iterable[str], exclude_doc: str) -> set[str]:
    """Build a set of identifier words present in tracked text files."""
    words: set[str] = set()
    word_re = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")
    for rel in tracked:
        if rel == exclude_doc:
            continue
        full = root / rel
        try:
            st = full.stat()
            if not full.is_file() or st.st_size > MAX_SCAN_BYTES:
                continue
            raw = full.read_bytes()
        except OSError:
            continue
        if b"\x00" in raw[:4096]:
            continue
        text = raw.decode("utf-8", errors="ignore")
        words.update(word_re.findall(text))
    return words


def check_mermaid_blocks(
    doc_rel: str,
    blocks: list[tuple[int, str]],
    *,
    run_mmdc: bool,
) -> list[str]:
    issues: list[str] = []
    for start_line, body in blocks:
        for offset, line in enumerate(body.splitlines()):
            lineno = start_line + offset
            if MERMAID_HTML_RE.search(line):
                issues.append(
                    f"{doc_rel}:{lineno}: mermaid label contains HTML tag ({line.strip()})"
                )
            if MERMAID_UNQUOTED_LABEL_RE.search(line):
                issues.append(
                    f"{doc_rel}:{lineno}: mermaid node label has unquoted parentheses ({line.strip()})"
                )
        if run_mmdc:
            mmdc = shutil.which("mmdc")
            if not mmdc:
                issues.append(f"{doc_rel}:{start_line}: --mermaid requested but mmdc not found on PATH")
                continue
            with tempfile.TemporaryDirectory(prefix="check-arch-mmdc-") as td:
                src = Path(td) / "diagram.mmd"
                out = Path(td) / "diagram.svg"
                src.write_text(body + "\n", encoding="utf-8")
                proc = subprocess.run(
                    [mmdc, "-i", str(src), "-o", str(out)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if proc.returncode != 0:
                    detail = (proc.stderr or proc.stdout).strip().splitlines()[:2]
                    issues.append(
                        f"{doc_rel}:{start_line}: mmdc failed ({' | '.join(detail)})"
                    )
    return issues


def check_document(
    root: Path,
    doc_rel: str,
    tracked: list[str],
    *,
    ignores: set[str],
    run_mmdc: bool = False,
) -> list[str]:
    doc_file = root / doc_rel
    text = doc_file.read_text(encoding="utf-8")
    files, dirs, top_dirs = build_repo_index(tracked)
    prose_lines, mermaid_blocks = split_prose_and_mermaid(text)

    findings: list[str] = []
    symbol_refs: list[tuple[int, str]] = []

    for lineno, line in prose_lines:
        for match in INLINE_CODE_RE.finditer(line):
            token = match.group(2).strip()
            if not token or PLACEHOLDER_RE.search(token):
                continue
            if PATH_TOKEN_RE.match(token):
                stripped = LINE_SUFFIX_RE.sub("", token).removeprefix("./")
                norm = posixpath.normpath(stripped).strip("/")
                if not norm or norm.startswith("..") or "/" not in norm:
                    continue
                if norm.split("/", 1)[0] not in top_dirs:
                    continue
                if norm in ignores:
                    continue
                if norm not in files and norm not in dirs:
                    findings.append(f"{doc_rel}:{lineno}: missing path `{token}`")
                continue

            sym = extract_symbol_candidate(token)
            if sym and sym not in ignores:
                symbol_refs.append((lineno, sym))

    if symbol_refs:
        repo_words = collect_repo_words(root, tracked, doc_rel)
        seen_missing: set[str] = set()
        for lineno, sym in symbol_refs:
            if sym not in repo_words and sym not in seen_missing:
                seen_missing.add(sym)
                findings.append(f"{doc_rel}:{lineno}: missing symbol `{sym}`")

    findings.extend(check_mermaid_blocks(doc_rel, mermaid_blocks, run_mmdc=run_mmdc))
    return findings


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Verify paths, symbol names, and Mermaid blocks in an architecture doc."
    )
    parser.add_argument("doc", nargs="?", default="docs/architecture.md", help="Repo-relative doc path")
    parser.add_argument("--mermaid", action="store_true", help="Validate Mermaid blocks using mmdc")
    parser.add_argument("--ignore", default=".arch-namesignore", help="Optional ignore list file")
    args = parser.parse_args(argv)

    try:
        root, tracked = detect_repo_root_and_files(Path(os.getcwd()))
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    doc_path = Path(args.doc)
    resolved_doc = (doc_path if doc_path.is_absolute() else root / doc_path).resolve()
    try:
        doc_rel = resolved_doc.relative_to(root.resolve()).as_posix()
    except ValueError:
        print(f"Document is outside repo root: {args.doc}", file=sys.stderr)
        return 2

    if not (root / doc_rel).is_file():
        print(f"Document not found: {doc_rel}", file=sys.stderr)
        return 2

    ignores = load_ignores(root / args.ignore)
    findings = check_document(root, doc_rel, tracked, ignores=ignores, run_mmdc=args.mermaid)
    if findings:
        for item in findings:
            print(item)
        return 1
    print(f"check-arch-names: {doc_rel} OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
