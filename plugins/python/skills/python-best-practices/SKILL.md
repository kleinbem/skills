---
name: python-best-practices
description: >-
  Write idiomatic, robust, maintainable Python. Use this skill whenever you write, review,
  refactor, debug, or explain Python code: packages, modules, functions, classes,
  dataclasses, protocols, type annotations, error handling, async or concurrent code,
  pyproject.toml, tests, or docstrings. Trigger on any mention of Python, pyproject.toml,
  .py files, pytest, ruff, pyright, mypy, uv, typing, asyncio, or dataclasses, even when
  the user does not ask for "best practices" or "idiomatic" code. Synthesized from PEP 8 &
  PEP 20, the Google Python Style Guide, Effective Python, Fluent Python, the Python
  Typing Specification, and the Python Packaging User Guide.
---

# Python best practices

Distilled from PEP 8 / PEP 20, the Google Python Style Guide, *Effective Python*, *Fluent
Python*, the Python Typing Specification, and the Python Packaging User Guide, with a
condensed digest of each area in `references/`. Where guides disagree, this file says
which to follow and why.

## 1. Mindset

- **Write Python-shaped code.** Don't port Java, C++, Go, or Rust idioms one-to-one.
  Prefer plain functions and modules over classes that exist only to hold static methods,
  attributes and `@property` over `get_x()`/`set_x()` wrappers, context managers (`with`)
  over manual cleanup calls, and `Protocol` or duck typing over deep inheritance trees.
  `Manager`, `Helper`, `Util`, and `Factory` classes are smells.
- **Make invalid states unrepresentable.** Push invariants into data types and
  constructors: frozen dataclasses, `StrEnum` / `Enum` instead of magic strings,
  discriminated unions instead of "field X is only valid when mode is Y", `NewType` for
  distinct IDs or units, and `__post_init__` or factory methods that validate once at the
  boundary. Let the type checker catch mistakes a comment can only warn about.
- **Application code is not library code.** Public libraries (anything with external
  callers) follow the API-design, typing, `__all__`, and deprecation rules strictly.
  Applications and scripts should favor simplicity and directness: concrete types,
  straightforward config dataclasses, flat modules, and no speculative abstractions.
- **Prefer modern Python features up to the project's floor.** Always check
  `requires-python` in `pyproject.toml` and reach for the newest idioms it unlocks rather
  than defaulting to stale 3.8/3.9 habits. Keep Ruff's `UP` (`pyupgrade`) and `FURB`
  (`refurb`) rules enabled with `target-version` matching `requires-python` so legacy
  forms are caught automatically.
- **Let the tools do the work.** `ruff format` owns formatting, `ruff check` owns lint and
  import sorting, `pyright` or `mypy` owns type safety, `pytest` owns behavior. Spend your
  attention on data modeling and clarity.

## 2. Before you hand back code

If the project defines a check command (for example a `just`, `make`, `tox`, or `nox`
target), run it and fix everything it reports. Otherwise, run these and fix everything
they report:

```bash
ruff format --check .
ruff check .
pyright          # or: mypy --strict src
pytest
```

- Fix a lint or type error rather than silencing it. When a suppression is genuinely
  required for one line, name the exact code and say why: `# noqa: S603  # fixed binary`
  or `# type: ignore[arg-type]  # upstream stub lacks PathLike`. Never add bare `# noqa`,
  bare `# type: ignore`, or file-wide disables for convenience.
- Don't mix formatters (`black` + `isort` + `flake8`) on new projects: `ruff format` and
  `ruff check` replace them in one tool with one config in `pyproject.toml`.
- Configure lints and type checking once in `pyproject.toml`, using two tiers:
  - **Baseline (all projects: applications, scripts, native bindings):**
    - `[tool.ruff.lint]` `select = ["E", "F", "W", "I", "UP", "B", "SIM", "RUF", "S",
      "ASYNC", "BLE", "DTZ", "PTH", "PERF", "FURB", "C4", "PIE", "RET"]` with
      `ignore = ["E501"]` (let the formatter own wrapping) and `per-file-ignores` for
      `tests/**` (`["S101", "S105", "S106", "S310", "S603"]`) and `scripts/**`
      (`["S108", "S603", "S607"]`).
    - `[tool.pyright]` `typeCheckingMode = "standard"`, `strict = ["src/<pkg>"]` (strict
      on library/app source, standard on tests), plus `reportUnusedImport = "error"`,
      `reportUnusedVariable = "error"`, `reportUnnecessaryCast = "error"`,
      `reportMatchNotExhaustive = "error"`. (Or `mypy --strict` on source.)
  - **Strict (public libraries):** add `py.typed` (PEP 561), explicit `__all__`, Ruff
    docstring, logging, and annotation rules (`"D"`, `"ANN"`, `"TC"`, `"PYI"`, `"G"`),
    `pyright` strict on all public modules, and `mypy --strict` in CI so callers on
    either checker stay clean.

## 3. Prefer modern Python over legacy idioms

Use the modern standard feature whenever `requires-python` allows it — newer stdlib and
language constructs eliminate boilerplate, third-party dependencies, and whole classes of
bugs:

| Prefer (modern) | Floor | Over (legacy) |
|---|---|---|
| `list[T]`, `dict[K, V]`, `collections.abc.Sequence[T]` | 3.9+ | `typing.List`, `typing.Dict`, `typing.Sequence` |
| `str.removeprefix` / `removesuffix`, `d1 \| d2` | 3.9+ | `lstrip`/`rstrip` for suffixes, `{**d1, **d2}` |
| `X \| None`, `match`/`case`, `@dataclass(slots=True, kw_only=True)` | 3.10+ | `Optional[X]`, `Union[X, Y]`, `isinstance` chains |
| `tomllib`, `enum.StrEnum`, `datetime.UTC`, `typing.Self`, `assert_never` | 3.11+ | `tomli`/`toml`, `class E(str, Enum)`, `timezone.utc` / `utcnow()`, bound `TypeVar` |
| `asyncio.TaskGroup`, `asyncio.timeout`, `ExceptionGroup` / `except*` | 3.11+ | bare `asyncio.gather`, `asyncio.wait_for`, fire-and-forget tasks |
| `def f[T](...)`, `class C[T]`, `type Alias = ...`, `@override`, `itertools.batched` | 3.12+ | module-level `TypeVar`, `TypeAlias`, manual chunking loops |
| `tarfile.extractall(..., filter="data")` | 3.12+ | unfiltered `tarfile.extractall()` |
| `typing.TypeIs`, `TypedDict` `ReadOnly`, `@warnings.deprecated` | 3.13+ | `typing.TypeGuard`, manual `DeprecationWarning` wrappers |
| Deferred annotations by default (PEP 649), `compression.zstd`, `string.templatelib` (`t"..."`) with a context-aware processor, `except A, B:`, `InterpreterPoolExecutor` | 3.14+ | `from __future__ import annotations` (after checking runtime annotation readers), third-party `zstandard`, unescaped f-strings (note: a `t"..."` alone returns a `Template` and still requires an HTML sanitizer or parameterized SQL builder) |
| Module-scope `lazy import` (PEP 810; forbidden inside functions), built-in `frozendict` (PEP 814), built-in `sentinel()` (PEP 661), `[*xs for xs in ...]` (PEP 798), `profiling.sampling` (Tachyon) | 3.15+ | function-local import workarounds, `MappingProxyType` / tuple-of-pairs workarounds, `_MISSING = object()`, `itertools.chain` for simple flattening |
| `pathlib.Path`, `importlib.resources`, `subprocess.run`, `pyproject.toml` + `uv` + `ruff` | all | `os.path`, `pkg_resources`, `os.system`, `setup.py` + `requirements.txt` + `black`/`isort`/`flake8` |

When maintaining a library with an older floor (e.g., `>=3.10`), adopt every feature up to
that floor and use `typing_extensions` for backportable typing constructs only — never
assume `from __future__ import annotations` backports runtime behavior.

## 4. Types and data modeling

### Annotate boundaries thoroughly

- Annotate every function parameter and return type in application and library source
  (including `-> None`). Local variables rarely need annotations unless the inferred type
  is too narrow (`results: list[str] = []`) or too wide.
- Use built-in generics (`list[str]`, `dict[str, int]`, `tuple[int, ...]`, Python 3.9+)
  and `|` unions (`str | None`, Python 3.10+) rather than `typing.List`, `typing.Dict`, or
  `typing.Optional` (Ruff `UP006`, `UP007`). For older floors, fall back to the `typing`
  equivalents (`from __future__ import annotations` avoids import-time errors for
  annotation-only uses, but does not make `list[str]` or `str | None` valid at runtime,
  and is unnecessary on Python 3.14+ where PEP 649 defers annotations by default).
- **Avoid `Any`.** Use `object` for an unknown value that you narrow with `isinstance` or
  a `TypeIs` guard; use `TypeVar` / `[T]` when a relationship between input and output
  types matters. When `Any` is unavoidable at a dynamic boundary (JSON, FFI), isolate it
  in the boundary parser and convert to typed domain models immediately. Never sprinkle
  `cast(...)` to quiet a type error without a comment proving the runtime invariant.
- **Accept abstract read-only types, return concrete types.** Because `list` and `dict` are
  invariant, a function taking `list[float]` rejects `list[int]`. Take `collections.abc`
  abstractions on parameters and return concrete types (or `Iterator[T]` for lazy streams):

  | Parameter (prefer) | Instead of | Why |
  |---|---|---|
  | `Sequence[T]` | `list[T]` | Covariant; accepts `list`, `tuple`, custom sequences |
  | `Mapping[K, V]` | `dict[K, V]` | Covariant in `V`; promises no mutation |
  | `Iterable[T]` | `list[T]` | Works with generators, sets, tuples when only iterating once |
  | `Collection[T]` | `list[T]` / `set[T]` | Needs `len()` and `in` without ordering |
  | `Set[T]` (from `collections.abc`) | `set[T]` | Accepts `set`, `frozenset`, `dict.keys()` |
  | `os.PathLike[str] \| str` | `str` (or `Path` in public libs) | Accepts `Path` and strings at library boundaries |

  Application internals that naturally pass `Path` or `list[Item]` everywhere can stay
  concrete when abstraction adds no value. Never mutate a `Sequence` or `Mapping`
  parameter; if a function mutates in place, take `list[T]` / `MutableSequence[T]` /
  `MutableMapping[K, V]` explicitly and return `None`.

### Model the domain with types

- **Value objects:** `@dataclass(frozen=True, slots=True)` by default (3.10+). `frozen=True`
  prevents attribute reassignment (shallow immutability) and `slots=True` cuts memory
  overhead and catches typoed attribute assignments. Hashability and deep immutability
  still depend on the fields — use immutable, hashable field types (`tuple`, `frozenset`,
  or 3.15's built-in `frozendict`) instead of `list`/`dict` when those guarantees matter.
  Drop `frozen=True` only for genuinely stateful entities.
- **Closed choices:** `enum.StrEnum` (3.11+) or `enum.Enum`, never bare magic strings
  scattered across `if mode == "fast":` checks. Use `Literal["a", "b"]` for small
  wire-level or keyword-argument sets where importing an enum would hurt call-site
  ergonomics.
- **Discriminated unions over optional-field bags.** Don't represent mutually exclusive
  states as one class with five `| None` fields and a comment saying which fields are
  populated. Model each state as a small frozen dataclass and union them, then exhaustively
  handle every branch with `typing.assert_never`:

  ```python
  @dataclass(frozen=True, slots=True)
  class Pending:
      queued_at: datetime

  @dataclass(frozen=True, slots=True)
  class Completed:
      duration_s: float
      output_path: Path

  type JobState = Pending | Completed  # 3.12+; use TypeAlias on 3.10–3.11

  def format_state(state: JobState) -> str:
      match state:
          case Pending(queued_at=ts):
              return f"queued since {ts.isoformat()}"
          case Completed(duration_s=dt):
              return f"done in {dt:.2f}s"
          case _:
              assert_never(state)
  ```

- **Newtypes for semantic distinctions:** `UserId = NewType("UserId", int)` and
  `OrderId = NewType("OrderId", int)` prevent swapped arguments at zero runtime cost. When
  an invariant must be enforced at runtime (e.g., positive port, non-empty slug), wrap it
  in a small frozen dataclass that validates in `__post_init__`.
- **Wire / JSON shapes:** `TypedDict` for structured dicts you don't own or pass straight
  to JSON; `pydantic` or `msgspec` when validating untrusted external input at an API or
  config boundary. Keep validation libraries at the edge rather than leaking their base
  classes through every internal module unless the app is built around them.
- **Structural interfaces with `Protocol`:** define a narrow `typing.Protocol` where a
  caller consumes a capability (`class Closer(Protocol): def close(self) -> None: ...`),
  not on the provider side. Prefer `Protocol` over `abc.ABC` unless you need shared
  template-method implementation or runtime registration. Mark overrides with
  `@typing.override` (3.12+) so base-class renames fail type checking.

## 5. Functions, classes, and API design

### Naming

Follow PEP 8 (where Google's older `CapWords` method style differs, PEP 8 wins):

| Item | Case | Notes |
|---|---|---|
| Modules, packages | `short_snake_case` | Short, all-lowercase; avoid hyphens |
| Functions, methods, variables, attributes | `snake_case` | Predicates: `is_valid`, `has_token` |
| Classes, exceptions, type aliases | `PascalCase` | Acronyms follow PEP 8: `HTTPClient` or `HttpClient` — pick one per repo |
| Constants (module/class level) | `SCREAMING_SNAKE_CASE` | Annotate with `Final` when exported |
| Internal / non-public names | `_leading_underscore` | Double underscore (`__x`) only for mixin name-mangling, not privacy |
| Type parameters | short descriptive `PascalCase` | `T`, `K`, `V`, `ItemT` |

- No `get_` / `set_` prefixes for plain attributes: expose the attribute directly, and
  upgrade to `@property` later if computed logic or validation becomes necessary. Reserve
  `get_*` for operations that do work, I/O, or may miss (`dict.get`, `get_user`).
- Alternate constructors are `@classmethod`s named `from_<source>`: `Config.from_toml`,
  `Record.from_dict`, returning `Self` (3.11+).
- Don't repeat the module or package name inside a class name (`orders.Order`, not
  `orders.OrderModel` or `orders.OrdersOrder`). Avoid `Manager`, `Service`, `Helper`,
  `Util`, and `Misc`.

### Signatures and defaults

- **Never use mutable defaults** (`def f(items: list[str] = [])` is a classic shared-state
  bug; Ruff `B006`). Default to `None` and allocate inside, or use `field(default_factory=...)`
  on dataclasses:

  ```python
  def add_tags(name: str, tags: Sequence[str] | None = None) -> list[str]:
      result = list(tags) if tags is not None else []
      result.append(name)
      return result
  ```

- **Use keyword-only parameters (`*`) generously.** Any `bool` parameter, optional tuning
  knob, or function with more than three parameters should put options after `*`:
  `def render(doc: Document, *, include_toc: bool = False, max_depth: int = 3) -> str:`.
  `render(doc, True, 3)` is unreadable at the call site; `render(doc, include_toc=True)` is
  self-documenting and allows reordering or adding options without breaking callers. When
  a flag could grow a third mode, use a `StrEnum` instead of `bool`.
- **Use positional-only parameters (`/`)** in public libraries when the parameter name is
  incidental (`def sqrt(x: float, /) -> float:`) or accepts `**kwargs` that might collide
  with a parameter name.
- **Avoid `**kwargs` pass-throughs** in application code unless wrapping a well-known API
  (and then preserve types with `ParamSpec` or `Unpack[TypedDict]`). Explicit parameters
  give IDE completion, type checking, and readable tracebacks.
- **Keep functions focused.** If a function takes more than ~4-5 related parameters, group
  them into a frozen dataclass (`SearchOptions`, `RetryPolicy`).

### Classes, composition, and data model

- **Don't write a class when a function or module will do.** A class with `__init__` and
  one method is usually a function or closure; a class of only `@staticmethod`s is a module.
- **Prefer composition over inheritance.** Deep inheritance hierarchies couple subclasses
  to base-class internals and break under refactoring. Delegate to composed collaborators
  described by `Protocol`s; keep inheritance shallow (exception hierarchies, small
  framework base classes).
- **Use `@dataclass` instead of hand-writing boilerplate** `__init__`, `__repr__`, and
  `__eq__`. Validate invariants in `__post_init__`. Use `field(repr=False)` on
  tokens/passwords to keep them out of generated `__repr__` (and redact explicitly for
  `dataclasses.asdict()` or direct field logging).
- **Keep `__eq__` and `__hash__` consistent.** Two equal objects must have the same hash,
  and a hashed object's key fields must never mutate while in a `set` or `dict`. When
  writing `__eq__` by hand, return `NotImplemented` (not `False`) for unrelated types so
  Python tries the reflected comparison.
- **Properties must be fast and side-effect-free.** Don't hide network calls, disk I/O, or
  expensive computation behind `@property`; make those explicit methods (`fetch_profile()`,
  `load_config()`).

### Public API and evolution

- **Private by default.** Prefix internal modules (`_parser.py`) and helpers (`_normalize`)
  with a leading underscore. Every public module and package `__init__.py` in a library
  defines `__all__` explicitly so type checkers, linters, and users agree on what is
  supported.
- **Keep `__init__.py` light.** Re-export the public surface; avoid I/O, network calls,
  subprocess launches, or heavy optional imports at import time.
- **Treat parameter names as part of the public API** unless positional-only (`/`), because
  Python callers pass arguments by keyword. Deprecate with
  `warnings.warn("...", DeprecationWarning, stacklevel=2)` (or `@warnings.deprecated` on
  3.13+) before removing in a major release.

### Refactoring someone else's code

- Fix every smell in scope, not just formatting: mutable default arguments, bare `except:`
  or broad `except Exception:` that hides bugs, missing `from exc` on re-raised errors,
  naive `datetime.now()`, string path concatenation instead of `Path`, `open()` without
  `with` or `encoding="utf-8"`, `shell=True` subprocess calls, untyped public functions,
  and positional boolean flags.
- Preserve observable behavior unless changing it is the task: same outputs, ordering,
  edge cases, and public exception types. If a signature or exception type must change,
  call out the before/after explicitly.
- Preserve quirks you don't understand and flag them rather than silently "fixing" them.
- If the module lacks tests, write characterization tests pinning current behavior before
  refactoring.

## 6. Errors and exceptions

- **Choose EAFP vs LBYL intentionally.** Python's standard style is EAFP ("easier to ask
  forgiveness than permission") for race-prone operations like file I/O, lock acquisition,
  and dict lookups on the common path. Use LBYL (`if key in mapping:`, `mapping.get(key)`,
  `if path.is_dir():`) when a check is cheap, race-free, and avoids wrapping a large block
  in `try`. Never wrap ten lines in one `try` when only one call can raise — keep `try`
  blocks tight and put follow-up code in `else:`.
- **Catch the narrowest exception type.**
  - Never write bare `except:` (Ruff `E722`): it catches `KeyboardInterrupt`, `SystemExit`,
    and `asyncio.CancelledError`.
  - Avoid `except Exception:` (Ruff `BLE001`) except at top-level boundaries (CLI `main`,
    HTTP handler, worker loop) where you log with `logger.exception(...)` and either
    convert to an exit code / error response or re-raise. Never silently pass
    (`except Exception: pass`).
- **Always chain exceptions** (`raise ... from exc`, Ruff `B904`). Losing the original
  cause makes debugging guesswork. Use `raise DomainError("...") from None` only when you
  deliberately hide an implementation-detail exception (like an internal `KeyError` turned
  into a public `LookupError`). Inside an `except` handler that re-raises the same error
  after cleanup or logging, use bare `raise` to preserve the original traceback.
- **Design a clear exception hierarchy for libraries.** Define one base exception per
  package (`class MyLibError(Exception): ...`) and inherit domain exceptions from it.
  Add a subclass only when callers need to catch it separately; otherwise reuse built-ins
  (`ValueError`, `TypeError`, `KeyError`, `TimeoutError`) or attach structured attributes
  (`path`, `status_code`) to the error instance. Error messages should name the offending
  value or context (`f"invalid port {port!r}: expected 1..65535"`).
- **Never use `assert` for runtime validation or security checks** (Ruff `S101`). Running
  Python with `-O` strips every `assert` statement. Raise `ValueError` / `TypeError` (or a
  domain exception) for bad inputs, and reserve `assert` for tests and unreachable
  internal invariants (such as narrowing for type checkers when already guaranteed).
- **Deterministic cleanup via context managers, never `__del__`.** Every open file,
  socket, lock, DB connection, or temporary directory belongs in a `with` / `async with`
  block (or `contextlib.ExitStack` / `AsyncExitStack` for dynamic resource counts).
  `__del__` runs at unpredictable times, may be skipped at interpreter shutdown, and
  silently swallows exceptions. For reusable cleanup helpers, prefer
  `@contextlib.contextmanager` with `try` / `finally` over writing `__enter__`/`__exit__`
  boilerplate.

## 7. Everyday idioms and pitfalls

- **Paths and files:** use `pathlib.Path` over `os.path` and string slicing (Ruff `PTH`).
  For **text-mode** I/O (`open(..., "r"/"w")`, `Path.read_text()`, `Path.write_text()`),
  specify `encoding="utf-8"` explicitly (enforceable via Ruff preview rule `PLW1514` when
  `preview = true`; Python 3.15 defaults to UTF-8 via PEP 686, but explicit
  `encoding="utf-8"` keeps code portable on `<3.15`) — omit `encoding` for binary mode
  (`"rb"`/`"wb"`). Write atomically (write a temp file in the same directory, `fsync` if
  durability matters, preserve permissions if replacing an existing file, `os.replace`)
  when partial writes would corrupt state.
- **Time and dates:** always use timezone-aware datetimes: `datetime.now(UTC)` (3.11+;
  `datetime.now(timezone.utc)` on 3.10), never naive `datetime.now()` or deprecated
  `datetime.utcnow()` (Ruff `DTZ`). Measure elapsed durations and timeouts with
  `time.monotonic()` or `time.perf_counter()`, never `time.time()` (wall clocks jump on
  NTP/DST).
- **Identity, equality, and truthiness:**
  - Always compare singletons with `is` / `is not`: `if x is None:`, never `== None`.
  - Use `isinstance(x, MyType)` rather than `type(x) is MyType` (unless you specifically
    need to reject subclasses, e.g., `bool` is a subclass of `int`!).
  - Distinguish "missing" (`if val is not None:`) from "falsy" (`if val:`): `0`, `0.0`,
    `""`, and `[]` are all falsy and silently fall into default branches when checked with
    `if not val:` or `val or default`.
- **Iteration and comprehensions:**
  - Use comprehensions and generator expressions when they read clearly in 1-2 lines;
    switch to an explicit `for` loop for nested logic, side effects, or complex
    conditionals. Never use a list comprehension solely for side effects.
  - Use `enumerate(xs)` instead of `range(len(xs))`, `zip(a, b, strict=True)` (Ruff
    `B905`) when inputs must match length, `any()` / `all()` with generator expressions,
    and `collections` (`Counter`, `defaultdict`, `deque`) or `itertools` instead of
    hand-rolled bookkeeping.
  - Never mutate a list, set, or dict while iterating over it; iterate over a copy
    (`list(d)`) or build a new collection.
- **Strings and logging:**
  - Use f-strings for formatting, `"".join(parts)` instead of repeated `+=` in loops, and
    `str.removeprefix` / `str.removesuffix` instead of `lstrip`/`rstrip` (which strip
    character sets, not prefixes; Ruff `B005`).
  - Use `logging.getLogger(__name__)` per module, never the root logger directly and never
    `print()` for diagnostics (except CLI stdout). Never configure handlers inside library
    code (only `NullHandler` if needed); let the application call `logging.basicConfig` or
    `dictConfig`.
  - Pass lazy formatting arguments to `logging` (`logger.debug("parsed %d items from %s",
    n, path)`), not f-strings (Ruff `G004`), so disabled levels skip interpolation — or
    use structured logging (`structlog` / `extra={...}`). Never log secrets or raw
    credentials.
- **Security hygiene (Ruff `S`):**
  - `subprocess.run(["git", "status"], check=True)` with an argument list — never
    `shell=True` with interpolated strings (`S602`).
  - `yaml.safe_load`, never `yaml.load` (`S506`). Never unpickle (`pickle.loads`, `S301`)
    untrusted bytes, and never `eval`/`exec` untrusted strings.
  - `secrets.token_urlsafe` / `secrets.compare_digest` (`hmac.compare_digest`) for tokens
    and secret comparisons, never `random` or `==`.
  - Parameterized SQL queries (`cursor.execute("SELECT ... WHERE id = ?", (uid,))`), never
    string interpolation.
  - `tempfile.TemporaryDirectory()` / `NamedTemporaryFile()`, never hardcoded `/tmp/foo`.
  - For tar archives on Python 3.12+, pass `tarfile.extractall(..., filter="data")`. On
    older Python or with `zipfile`, validate both member paths and symlink/hard-link
    targets plus extraction order (or reject links outright, so a symlink cannot redirect
    later writes outside the destination).
  - For untrusted archives, bound total extracted size and member count on every Python
    version (for both `tarfile` and `zipfile`); `filter="data"` does not enforce size or
    count limits.
- **Imports:** absolute imports everywhere (short relative imports are fine inside a
  package for tight siblings). No wildcard imports (`from mod import *`). Group imports as
  stdlib, third-party, first-party (Ruff `I` sorts automatically). Gate type-only imports
  that would cause cycles or heavy startup costs behind `if TYPE_CHECKING:` (Ruff `TC`),
  and use module-scope `lazy import` (PEP 810, 3.15+; not allowed inside functions) for
  heavy optional or CLI-subcommand runtime imports.
- **Closure late-binding trap:** closures in loops capture the variable, not its value at
  each iteration (`[lambda: i for i in range(3)]` returns `[2, 2, 2]`; Ruff `B023`). Bind
  explicitly with `functools.partial(fn, i)` or a default argument `lambda i=i: i`.

## 8. Concurrency and async

Pick the concurrency primitive by workload:

| Workload | Reach for |
|---|---|
| High-concurrency network/disk I/O | `asyncio` |
| Blocking C/I/O libraries, moderate concurrency | `concurrent.futures.ThreadPoolExecutor` |
| CPU-bound work under the GIL | `ProcessPoolExecutor` or `InterpreterPoolExecutor` (3.14+, PEP 734) |
| CPU-bound work on free-threaded Python (3.13t / 3.14t+, PEP 779) | `ThreadPoolExecutor` with explicit locking |

- **Structured concurrency with `asyncio.TaskGroup`** (3.11+): prefer `async with
  asyncio.TaskGroup() as tg:` over bare `asyncio.gather` or fire-and-forget
  `asyncio.create_task`. `TaskGroup` cancels sibling tasks on failure and propagates all
  errors cleanly via `ExceptionGroup` (`except*`).
- **Hold references to detached tasks** (Ruff `RUF006`): if you must call
  `asyncio.create_task(coro)` outside a `TaskGroup`, store the `Task` in a set and remove
  it via `task.add_done_callback(background_tasks.discard)`. The event loop holds only a
  weak reference and can garbage-collect an unreferenced task mid-execution.
- **Never block the event loop** (Ruff `ASYNC`): inside `async def`, don't call
  `time.sleep`, sync `requests`/`urllib`, `subprocess.run`, sync file I/O on slow storage,
  or heavy CPU loops. Use `asyncio.sleep`, `httpx`/`aiohttp`,
  `asyncio.create_subprocess_exec`, or offload blocking calls with
  `await asyncio.to_thread(fn, *args)`.
- **Timeouts and cancellation:** use `async with asyncio.timeout(seconds):` (3.11+) around
  network and external waits — never leave an unbounded `await` on external I/O. Never
  swallow `asyncio.CancelledError`: if you catch it to roll back state, always `raise` it
  again so structured cancellation finishes.
- **Close async generators deterministically:** wrap async generators that hold resources
  in `async with contextlib.aclosing(agen):` so early `break` runs their `finally` block
  immediately rather than waiting for GC.
- **Libraries don't own the event loop.** Expose `async def` functions and let the
  application call `asyncio.run(...)`. Never call `asyncio.run()` deep inside library code
  (it crashes if a caller is already inside a running loop).
- **Thread and process safety:** prefer `queue.Queue` / `asyncio.Queue` over shared
  mutable structures. Acquire locks with `with lock:` over the narrowest scope; never hold
  a lock across blocking I/O or unknown callbacks. With `multiprocessing`, prefer `spawn`
  or `forkserver` over `fork` — forking a multithreaded process risks deadlocks (and
  Python 3.14 defaults away from `fork` on Linux for this reason).

## 9. Packaging, project layout, and dependencies

- **Single source of truth in `pyproject.toml`:** declare `[build-system]`, `[project]`
  (PEP 621), `requires-python`, `[dependency-groups]` (PEP 735) for dev/test/lint tools,
  and tool configs (`[tool.ruff]`, `[tool.pyright]`, `[tool.pytest.ini_options]`,
  `[tool.coverage.*]`). Avoid legacy `setup.py` / `setup.cfg` / `requirements.txt` for new
  projects unless required by an existing build system.
- **Use the `src/` layout** for installable packages (`src/<pkg>/...`, tests in `tests/`).
  Running `pytest` against a flat layout can silently test the raw source tree instead of
  the installed package (missing package data, broken entry points, or uncompiled native
  extensions).
- **Use `uv` for environments, lockfiles, and standalone scripts.** Commit `uv.lock` for
  applications and services so CI and production install exact versions; never pin exact
  transitive versions inside a library's `dependencies` array under `[project]`. For
  single-file utility scripts with third-party dependencies, embed PEP 723 inline script
  metadata (`# /// script`) so `uv run script.py` runs with no manual venv setup — and
  when reproducible dependency versions are required, lock them with `uv lock --script`
  and commit the adjacent lockfile.
- **Dependency bounds:** libraries declare loose lower bounds (`"httpx>=0.27,<1"`) and
  avoid upper caps unless a known breaking major exists; applications pin via lockfile.
  Audit dependencies periodically — every runtime dependency adds install weight, version
  conflicts, and supply-chain risk.
- **Package resources:** load bundled templates, schemas, or data files via
  `importlib.resources.files(__package__).joinpath("data.json")`, not fragile relative
  paths from the current working directory.
- **Ship `py.typed` (PEP 561)** as an empty marker file inside any typed library package
  so downstream `pyright` and `mypy` users actually see your annotations.
- **CLI entry points:** define `[project.scripts]` pointing to a small `main() -> int`
  function (raising `SystemExit(main())` in `__main__.py`), keeping business logic in
  importable functions so tests call it directly without spawning subprocesses.
- **Native extensions (`PyO3`/`maturin`, `cffi`, `ctypes`):** validate Python types and
  invariants at the wrapper boundary, release the GIL around blocking or CPU-heavy native
  work, and ship `.pyi` stub files beside the compiled module so static type checkers
  validate callers.

## 10. Docstrings and comments

- Write docstrings (`"""..."""`, PEP 257) on every public module, class, function, and
  method. Start with a concise imperative one-line summary (~72 chars), followed by a
  blank line and details only when needed.
- Match the repository's docstring style (default to Google style: `Args:`, `Returns:`,
  `Raises:`, `Examples:`). Do **not** repeat type annotations in docstring prose when the
  signature is already typed — document preconditions, units, ownership/mutation of inputs,
  side effects, concurrency guarantees, and what triggers each exception.
- `#` comments explain *why*, not *what*: subtle invariants, protocol quirks,
  `# TODO(issue-123): ...`, and workarounds with a link to the upstream issue. Don't leave
  commented-out code, history narratives, or redundant comments that restate the next line.

## 11. Tests

- **Use `pytest` with plain `assert`.** `pytest` rewrites assertions to print full diffs
  and intermediate values; reserve `unittest.TestCase` only when a repository requires
  stdlib-only tests.
- **Use fixtures and `@pytest.mark.parametrize`:** prefer small composable fixtures over
  inheritance-heavy test classes, and parametrize input/output matrices instead of
  copy-pasting tests or looping inside one test (which stops at the first failure).
- **Use built-in isolation fixtures:** `tmp_path` for temporary files (never hardcoded
  `/tmp/...`), `monkeypatch` for env vars and attributes (automatically restored),
  `capsys` / `caplog` for output and log assertions. Configure
  `addopts = "--strict-markers"` and `pytest-timeout` in `pyproject.toml`.
- **Assert specific exceptions and messages:** `with pytest.raises(ConfigError,
  match=r"missing host"):`, never bare `pytest.raises(Exception)` (which passes if a
  `TypeError` typo fires).
- **Test behavior, not mocks.** Assert observable outputs, state transitions, and error
  paths. Mocking internal private methods couples tests to implementation and passes even
  when the real integration breaks. Inject fakes or thin `Protocol` doubles at I/O
  boundaries instead.
- **Property-based tests with `hypothesis`** for parsers, encoders/decoders, state
  machines, and algebraic invariants (round-trips, idempotence, monotonicity).
- **Write a failing regression test before fixing a bug.** Keep unit tests hermetic: no
  real network, no dependence on `$HOME`, current timezone, or wall-clock sleep. For
  libraries, run tests across the supported `requires-python` versions.
- **Use coverage (`pytest --cov --cov-report=term-missing`)** to spot untested error paths
  and branches, not to chase 100% with low-value getter tests.

## 12. Performance, in order

Design for correctness and clarity first; profile (`profiling.sampling` / Tachyon on
3.15+, `cProfile`, `py-spy`, `scalene`, `timeit`, `tracemalloc`) before optimizing. When
profiling points to a hotspot:

1. **Fix the algorithm and data structure first:** `set` / `dict` membership (`O(1)`) over
   `list` scans (`O(n)`), `collections.deque.popleft()` over `list.pop(0)`, `bisect` or
   `heapq` over repeated sorting.
2. **Push loops into C via built-ins and stdlib:** `sum`, `any`, `all`, `min`, `max`,
   `"".join`, `itertools`, `operator.attrgetter` / `itemgetter`, and `re.compile` hoisted
   out of loops.
3. **Cut allocation and memory overhead:** stream with generators instead of materializing
   intermediate lists, use `@dataclass(slots=True)` for high-count records, `memoryview` /
   `bytearray` for binary slicing, and `functools.lru_cache(maxsize=...)` (always bounded
   on dynamic inputs so caches cannot leak unbounded memory — and avoid `@lru_cache` on
   methods of short-lived instances, which retains `self`; Ruff `B019`).
4. **Move compute off the Python bytecode loop:** vectorize numerical work with NumPy /
   Polars, or move genuinely CPU-bound kernels to a Rust (`PyO3`/`maturin`) or Cython
   extension.

## 13. Final checklist

Before returning Python code, confirm:

- The project's own check command (if defined) is clean; otherwise `ruff format --check .`,
  `ruff check .`, `pyright` (or `mypy --strict`), and `pytest` are clean.
- Code uses the modern Python features unlocked by `requires-python` in `pyproject.toml`
  (and nothing newer than that floor).
- Public functions and methods have full type annotations, no accidental `Any`, and
  read-only `Sequence` / `Mapping` / `Iterable` parameter types where appropriate.
- No mutable default arguments; optional flags and booleans are keyword-only (`*`);
  domains use frozen dataclasses (with immutable fields), `StrEnum`, or discriminated
  unions with `assert_never`.
- No bare `except:`, no silent `except Exception: pass`, every re-raised error uses
  `from exc` (or `from None` intentionally), and no `assert` guarding runtime input.
- Resources use `with` / `async with` (no `__del__`); file I/O uses `Path` with explicit
  `encoding="utf-8"` on text-mode operations (when supporting `<3.15`); datetimes are
  timezone-aware (`UTC`); subprocesses avoid `shell=True`.
- Async code uses `asyncio.TaskGroup` / `asyncio.timeout`, holds references to any
  detached tasks, never blocks the event loop, and never swallows `CancelledError`.
- Public libraries define `__all__`, ship `py.typed`, keep `__init__.py` side-effect-free,
  and document preconditions and raised exceptions in docstrings.
- Tests assert behavior (with `match=` on `pytest.raises`), stay hermetic (`tmp_path`,
  `monkeypatch`), and include a regression test for any bug fix.

## References

Read these when you need the reasoning behind a rule, edge cases, or copy-ready configs.
Each is a condensed digest of the authoritative sources.

- `references/pep8-and-google-style.md` (PEP 8, PEP 20, PEP 257, Google Python Style
  Guide): naming, layout, imports, docstrings, comments, and where guides diverge.
- `references/typing-and-data-modeling.md` (Python Typing Specification, PEPs
  484/544/585/604/612/649/661/675/681/695/728/742/747/814): variance, generics, `Protocol`
  vs `ABC`, dataclasses, `TypedDict`, `frozendict`, `sentinel`, `TypeIs`, `assert_never`,
  and `pyright` vs `mypy`.
- `references/effective-and-fluent-python.md` (*Effective Python*, *Fluent Python*):
  Pythonic data model, iterators, context managers, closures, descriptors, exceptions,
  and common traps with concrete fixes.
- `references/async-and-concurrency.md` (`asyncio`, `concurrent.futures`, `threading`,
  `multiprocessing`): structured concurrency, cancellation, blocking traps, `aclosing`,
  locking, and free-threaded Python.
- `references/packaging-and-tooling.md` (PyPA Packaging User Guide, Ruff, `uv`, `pytest`):
  `pyproject.toml` templates, two-tier Ruff and pyright/mypy configs, `src/` layout,
  PEP 723/735, `py.typed`, and testing/coverage setup.
