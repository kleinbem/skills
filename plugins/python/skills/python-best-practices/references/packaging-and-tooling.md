# Packaging, Tooling, and Testing (digest)

Sources: Python Packaging User Guide (https://packaging.python.org/), PEPs 517, 518, 561,
621, 723, and 735, Ruff documentation (https://docs.astral.sh/ruff/), `uv` documentation
(https://docs.astral.sh/uv/), Pyright, and `pytest`. Read this for copy-ready
`pyproject.toml` configs, project layout, two-tier linting, packaging, and test setup.

## Recommended project layout

Use the `src/` layout for every installable package (libraries and packaged CLIs):

```text
my-project/
├── pyproject.toml
├── uv.lock               # commit for apps/services; optional for pure libraries
├── README.md
├── LICENSE
├── src/
│   └── my_pkg/
│       ├── __init__.py   # minimal re-exports + explicit __all__
│       ├── __main__.py   # CLI entrypoint if applicable: raise SystemExit(main())
│       ├── py.typed      # PEP 561 marker (libraries)
│       └── _internal.py  # underscore-prefixed private modules
└── tests/
    ├── conftest.py
    └── test_core.py
```

Why `src/` beats flat layout: running `pytest` from the repo root won't accidentally
import the uninstalled source tree instead of the installed package. In CI, also test
against a non-editable wheel install and verify explicitly that each built wheel includes
`py.typed` and any package data (`for whl in dist/*.whl; do unzip -l "$whl"; done`, plus
tests that load resources via `importlib.resources` and run downstream type checks),
because merely importing the wheel won't catch missing marker or unread data files.

## Complete `pyproject.toml` template

### Baseline (applications, scripts, bindings)

```toml
[build-system]
requires = ["hatchling>=1.25"]   # or maturin for PyO3/Rust extensions
build-backend = "hatchling.build"

[project]
name = "my-pkg"
version = "0.1.0"
description = "Short one-line description"
readme = "README.md"
requires-python = ">=3.12"
dependencies = [
    "httpx>=0.27,<1",
]

[project.scripts]
my-pkg = "my_pkg.__main__:main"

[dependency-groups]
dev = [
    "pytest>=8.3",
    "pytest-cov>=6.0",
    "pytest-timeout>=2.3",
    "hypothesis>=6.112",
    "ruff>=0.11",
    "pyright>=1.1.390",
]

[tool.ruff]
target-version = "py312"
line-length = 100
src = ["src", "tests"]

[tool.ruff.lint]
select = [
    "E", "F", "W",        # pycodestyle & pyflakes
    "I",                  # isort
    "UP",                 # pyupgrade (modern syntax for target-version)
    "B",                  # flake8-bugbear (mutable defaults, B904/B905, etc.)
    "SIM",                # flake8-simplify
    "RUF",                # ruff-specific (RUF006 dangling tasks, etc.)
    "S",                  # bandit security checks
    "ASYNC",              # blocking calls inside async def
    "BLE",                # blind except Exception
    "DTZ",                # timezone-naive datetime calls
    "PTH",                # pathlib over os.path
    "PERF",               # performance anti-patterns
    "FURB",               # refurb modernizations
    "C4",                 # comprehension improvements
    "PIE",                # misc lints
    "RET",                # return statement consistency
]
ignore = ["E501"]         # ruff format handles line wrapping

[tool.ruff.lint.isort]
combine-as-imports = true

[tool.ruff.lint.per-file-ignores]
"tests/**" = ["S101", "S105", "S106", "S310", "S603"]
"scripts/**" = ["S108", "S603", "S607"]

[tool.pyright]
pythonVersion = "3.12"
include = ["src", "tests"]
strict = ["src"]
typeCheckingMode = "standard"
reportUnusedImport = "error"
reportUnusedVariable = "error"
reportUnnecessaryCast = "error"
reportMatchNotExhaustive = "error"

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "--strict-markers"
timeout = 60

[tool.coverage.run]
source = ["my_pkg"]
branch = true

[tool.coverage.report]
show_missing = true
exclude_also = [
    "if __name__ == .__main__.:",
    "if TYPE_CHECKING:",
    "@overload",
    "^\\s*\\.\\.\\.\\s*$",
]
```

### Strict tier additions (public libraries)

Add these when publishing a library consumed by external callers:

1. Add an empty `src/<pkg>/py.typed` file (PEP 561) and define `__all__` in every public
   module.
2. Extend `[tool.ruff.lint]` `select` with `"D"` (pydocstyle), `"ANN"` (missing
   annotations), `"TC"` (type-checking imports), `"PYI"` (stub hygiene), and `"G"` (lazy
   logging format), add the pydocstyle table, and update `"tests/**"` inside the existing
   `[tool.ruff.lint.per-file-ignores]` table (keeping `"scripts/**"` — don't duplicate the
   TOML table header):
   ```toml
   [tool.ruff.lint.pydocstyle]
   convention = "google"

   # Inside the existing [tool.ruff.lint.per-file-ignores] table above:
   # "tests/**" = ["ANN", "D", "S101", "S105", "S106", "S310", "S603"]
   ```
3. Add `"mypy>=1.13"` to `[dependency-groups]` `dev` and run `mypy --strict src` in CI
   alongside `pyright` strict:
   ```toml
   [tool.mypy]
   python_version = "3.12"
   strict = true
   warn_unreachable = true
   ```
4. Test across the full `requires-python` version matrix in CI (minimum supported minor
   through newest stable release).

## Standalone scripts (PEP 723)

For single-file scripts that need third-party libraries, embed inline metadata so
`uv run script.py` creates an isolated cached environment automatically:

```python
#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "httpx>=0.28",
#   "rich>=13.9",
# ]
# ///
```

PEP 723 declares bounds rather than pinning exact versions; when reproducibility matters,
generate and commit the adjacent lockfile with `uv lock --script script.py`.

## Dependency hygiene

- **Applications/services:** declare direct dependencies in the `dependencies` array under
  `[project]`, lock transitives with `uv lock`, commit `uv.lock`, and install with
  `uv sync --frozen` in containers. In CI test jobs, install non-editably and preserve
  that install when invoking tests (`uv sync --frozen --no-editable` followed by
  `uv run --no-sync pytest`, or `uv run --frozen --no-editable pytest`) so `uv run` does
  not silently re-sync an editable install of the raw source tree.
- **Libraries:** declare minimal lower bounds (`"pydantic>=2.7,<3"`) only where a known
  incompatible major exists; avoid arbitrary upper bounds (`<2` on well-behaved libs) that
  cause solver conflicts for downstream apps. Put dev/lint/test tools in
  `[dependency-groups]` (PEP 735), not `[project.optional-dependencies]`, so they don't
  pollute PyPI metadata.
- **Avoid unused dependencies and heavy optional deps:** gate optional integrations behind
  `[project.optional-dependencies]` (`extras`) and raise a helpful `ImportError` naming
  the extra (`pip install my-pkg[s3]`) when absent.

## Semver and API stability (libraries)

Breaking changes in Python include:

- Removing or renaming any symbol in `__all__` or a public module path.
- Renaming a non-positional-only parameter (callers pass arguments by keyword!).
- Reordering positional parameters or adding a required parameter without a default.
- Tightening a parameter type (e.g., `Sequence[T]` -> `list[T]`) or widening a return type
  (e.g., `str` -> `str | None`).
- Changing the exception class raised on an existing documented failure mode to one that
  does not inherit from the old class.

Deprecate for at least one minor release before removal using
`warnings.warn("use new_fn() instead", DeprecationWarning, stacklevel=2)` (or
`@warnings.deprecated("use new_fn() instead")` on 3.13+).

## `pytest` essentials

- **Hermetic fixtures:** `tmp_path` for filesystem state, `monkeypatch` for env vars and
  module attributes, `capsys`/`capfd` for stdout/stderr, `caplog` for log verification.
- **Async tests:** use `pytest-asyncio` with `asyncio_mode = "auto"` and
  `asyncio_default_fixture_loop_scope = "function"` in `[tool.pytest.ini_options]`.
- **Clean-env test checks:** ensure tests don't depend on `$HOME`, user dotfiles, network
  access, or local timezone (`TZ=UTC`, `HOME=/nonexistent`).
- **Parametrize with readable IDs:**
  ```python
  @pytest.mark.parametrize(
      ("raw", "expected"),
      [("0", 0), ("42", 42)],
      ids=["zero", "positive"],
  )
  def test_parse_count(raw: str, expected: int) -> None:
      assert parse_count(raw) == expected
  ```
- **Match exception messages:** `with pytest.raises(ParseError, match=r"negative count"):`
  prevents an unrelated exception of the same class from making the test pass falsely.
- **Property-based testing:** use `hypothesis` (`@given(st.text())`) to test parsers,
  serializers, canonicalizers, and round-trip invariants (`decode(encode(x)) == x`).
