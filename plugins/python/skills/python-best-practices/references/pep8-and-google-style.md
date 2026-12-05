# PEP 8, PEP 20, PEP 257 & Google Python Style Guide (digest)

Sources: PEP 8 (https://peps.python.org/pep-0008/), PEP 20
(https://peps.python.org/pep-0020/), PEP 257 (https://peps.python.org/pep-0257/), and the
Google Python Style Guide (https://google.github.io/styleguide/pyguide.html). Read this
for naming, imports, layout, docstrings, comments, and how conflicts between PEP 8 and
Google's guide are resolved.

## Guiding principles (PEP 20)

- Explicit is better than implicit; flat is better than nested; sparse is better than
  dense; readability counts.
- Errors should never pass silently unless explicitly silenced.
- In the face of ambiguity, refuse the temptation to guess.
- Consistency within a module or repository beats any single external preference — follow
  the existing codebase when editing legacy code, and follow these defaults on new code.

## Where PEP 8 and Google diverge (and which to follow)

| Topic | PEP 8 | Google Style Guide | Follow |
|---|---|---|---|
| Formatting / line length | 79 chars (or team limit up to 99) | 80 chars, 4-space indent | `ruff format` (88 or 100 chars per `pyproject.toml`) |
| Imports | Classes/functions may be imported directly (`from pathlib import Path`) | Import modules/packages only (`from pkg import mod`), except `typing`, `collections.abc`, `six` | **PEP 8**: direct imports of classes/types (`Path`, `dataclass`) are idiomatic; qualify ambiguous functions (`json.loads`, `os.replace`) |
| Method / function names | `snake_case` | `snake_case` (legacy Google code had `CapWords`) | **PEP 8**: always `snake_case` |
| Private attributes | Single `_leading` (convention); `__double` only to avoid subclass clashes | Same | Same — never use `__x` for routine privacy |
| Docstrings | PEP 257 structure, no mandated section format | Google sections (`Args:`, `Returns:`, `Raises:`) | **Google style** (unless the repo uses NumPy or Sphinx style) |
| Lexical scoping / nested defs | Allowed where clear | Allowed, avoid deeply nested closures | Same |

## Naming

- **Packages and modules:** short, all-lowercase, avoid underscores unless they improve
  readability (`http_client.py`, not `HttpClient.py`). Never shadow stdlib module names
  (`json.py`, `logging.py`, `types.py`, `email.py`).
- **Classes and exceptions:** `PascalCase`. Exception names end in `Error` when they
  represent errors (`ConfigError`, `RateLimitError`).
- **Functions, methods, variables, parameters:** `snake_case`. Name booleans and
  predicates positively (`is_enabled`, `has_cache`, `allow_redirects`) — double negatives
  like `not is_disabled` confuse readers.
- **Constants:** `SCREAMING_SNAKE_CASE` at module or class scope, annotated with `Final`
  when exported.
- **Single trailing underscore (`class_`, `type_`, `from_`):** only to avoid colliding
  with a Python keyword or built-in you actually need in scope.
- **Unused variables:** `_` (or `_unused` when naming the discarded value aids clarity).
- **Avoid meaningless names:** `data`, `info`, `item`, `obj`, `temp`, `val` outside tiny
  comprehensions; avoid `Manager`, `Helper`, `Util`, `Handler` unless it genuinely owns a
  lifecycle or framework role.

## Imports

- Always at top of module, after the module docstring and `from __future__ import ...`
  and before module constants/code.
- Order (enforced by Ruff `I`):
  1. Standard library imports
  2. Third-party imports
  3. First-party / local application imports
- One import per line for `import a`, `import b`; multi-name `from pkg import A, B` is
  fine and formatted by Ruff.
- **No wildcard imports** (`from mod import *`): they break static analysis, pollute the
  namespace, and hide where names originate.
- **Absolute imports** are preferred; relative imports (`from .parser import parse`) are
  fine inside a package for direct siblings, but avoid multi-level `from ...foo import x`.
- Put type-only imports that cause circular imports or slow startup inside
  `if TYPE_CHECKING:` (paired with `from __future__ import annotations` or quoted
  annotations on pre-3.14 code; Python 3.14+ evaluates annotations lazily by default via
  PEP 649). On Python 3.15+, prefer module-scope `lazy import` / `lazy from ... import ...`
  (PEP 810, forbidden inside functions) to defer heavy optional or CLI-subcommand runtime
  imports instead of hiding `import` statements inside functions.

## Formatting and layout

- Let `ruff format` handle spacing, quotes, trailing commas, and wrapping. Don't fight the
  formatter with `# fmt: off` except for hand-aligned lookup tables or matrices.
- Prefer implicit line continuation inside parentheses/brackets/braces over trailing `\`
  line continuations.
- Two blank lines around top-level functions and classes; one blank line between methods.
- Avoid semicolon-separated statements and single-line `if cond: return x` suites (Ruff
  `E701`/`E702`).
- Use **explicit `return None`** when a function returns a value on any branch (Ruff
  `RET503`); omit `return` (or use bare `return` for early exit) in `-> None` functions.

## Language hygiene from Google's guide

- **Main guard:** every executable script puts top-level execution behind
  `if __name__ == "__main__": raise SystemExit(main())` so importing it for tests or
  introspection never triggers side effects.
- **Global mutable state:** avoid module-level mutable globals (caches, connections,
  registries). Pass dependencies explicitly or wrap state in a class; module globals
  should be constants, loggers (`logger = logging.getLogger(__name__)`), or compiled
  regexes.
- **Default iterators and operators:** write `if key in d:` (not `if key in d.keys():`),
  `for line in f:` (not `for line in f.readlines():`), `for k, v in d.items():`.
- **Truthy / falsy checks:**
  - Use implicit falsiness (`if not items:`) for known sequences/mappings/sets when empty
    and non-empty are the only cases.
  - Use explicit `is None` / `is not None` whenever `None` means "unset" and `0`, `""`,
    `False`, or `[]` are valid distinct values.
  - Never compare booleans with `== True` / `is False` (`if flag:` / `if not flag:`).
  - Beware `if x:` on NumPy arrays or pandas objects (raises `ValueError: ambiguous truth
    value`) and on `datetime.time(0, 0)` (falsy in older Python, truthy since 3.5).
- **Avoid power features when plain code works:** metaclasses, dynamic `setattr` /
  `getattr` loops, `eval` / `exec`, monkey-patching stdlib or third-party modules, and
  frame inspection (`sys._getframe`) hurt readability, tooling, and type checking. Use
  `__init_subclass__`, decorators, or dataclasses instead of metaclasses.

## Docstrings (PEP 257 + Google style)

Every public module, class, function, and method gets a triple-double-quoted docstring:

```python
def load_records(path: Path, *, max_rows: int | None = None) -> list[Record]:
    """Read newline-delimited JSON records from disk.

    Blank lines are ignored. Stops early once ``max_rows`` records are read.

    Args:
        path: UTF-8 file containing one JSON object per line.
        max_rows: Optional upper bound on returned records; must be >= 0.

    Returns:
        Parsed records in file order.

    Raises:
        FileNotFoundError: If ``path`` does not exist.
        ValueError: If ``max_rows`` is negative or a line is malformed JSON.
    """
```

- First line: imperative mood ("Return ...", "Parse ...", "Validate ..."), ending with a
  period, fits on one line.
- Skip `Args:` / `Returns:` on tiny self-explanatory helpers where the signature and
  one-line summary say everything.
- Don't duplicate types from annotations inside `Args:` (`path (Path):` drifts out of
  sync when types change); document semantics, units, ranges, mutation, and edge cases.
- Document attributes on classes/dataclasses in an `Attributes:` section (or inline
  docstrings if your doc tool reads them) only when their names and types aren't enough.

## Comments

- Explain *why* a choice was made, what invariant holds, or what external quirk is worked
  around — never narrate syntax (`# increment i by 1`).
- Keep comments concise (1-3 lines). Put historical narratives and rejected alternatives
  in commit messages or PR descriptions, not inline comments.
- Actionable TODOs name an owner or issue (`# TODO(issue-42): drop once Python 3.11 is
  EOL`), never vague `# TODO: clean this up`.
- Delete dead code instead of commenting it out; version control keeps history.
