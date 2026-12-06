# Effective Python & Fluent Python (digest)

Sources: *Effective Python* (Brett Slatkin, 3rd ed.) and *Fluent Python* (Luciano Ramalho,
2nd ed.). Read this for idiomatic Python patterns, the Python data model (dunders),
iterators and generators, context managers, closures, descriptors, and subtle runtime
traps.

## The Python data model (dunders)

Implement Python's special methods so your types behave like built-ins rather than
inventing ad-hoc `.size()`, `.get_item()`, or `.to_string()` methods:

- **`__repr__` vs `__str__`:** `__repr__` is for developers and logs — unambiguous,
  ideally valid Python (`Point(x=1, y=2)`), with secrets redacted. `__str__` is for
  human-readable display (falls back to `__repr__` if omitted). `@dataclass` generates a
  good `__repr__` automatically.
- **Containers:** implement `__len__` and `__iter__` (and `__contains__` / `__getitem__`
  when appropriate) — or inherit from `collections.abc.Sequence` / `Mapping` to get all
  mixin methods (`index`, `count`, `keys`, `values`, `items`, `get`, `==`) consistent for
  free.
- **Equality and hashing:**
  - If you define `__eq__`, return `NotImplemented` for unrecognized types (`if not
    isinstance(other, Foo): return NotImplemented`), never `False`. Returning
    `NotImplemented` lets Python delegate to `other.__eq__(self)`.
  - Never implement `__hash__` on a mutable object whose equality depends on mutable
    state. Equal objects MUST have identical hashes (`a == b` implies `hash(a) ==
    hash(b)`). Python automatically sets `__hash__ = None` when you define `__eq__`
    without `__hash__`; keep it that way for mutable types.
  - Ordering: implement `__eq__` and `__lt__` and decorate with `@functools.total_ordering`
    (or use `@dataclass(order=True)` when field-order comparison is exact).
- **Boolean truthiness (`__bool__`):** Python falls back to `__len__` if `__bool__` is
  absent. Only define `__bool__` when "empty/zero" has a clear, unsurprising meaning.

## Iterators, generators, and lazy pipelines

- **Return generators (`Iterator[T]`) instead of building intermediate lists** when
  reading files, paginating APIs, or transforming large streams. Callers who need a list
  can write `list(items)`; callers who only need the first match avoid wasted work and
  memory.
- **Beware single-pass exhaustion:** an `Iterator` can only be iterated once, and even a
  custom `Collection` or `Sequence` is not guaranteed to return an independent iterator on
  every `__iter__` call. When a function iterates over an input twice, materialize
  `items = tuple(raw)` once at entry (or document and require a concrete repeatable
  container such as `tuple` or `list`).
- **Use `yield from`** to delegate to sub-generators cleanly (and preserve `send`/`throw`
  /return values).
- **Lean on `itertools` and `collections`:**
  - `itertools.batched(it, n, strict=...)` (3.12+; `strict` in 3.13+), `islice`,
    `chain.from_iterable`, `groupby` (remember: input must be sorted by the key first!),
    `pairwise`.
  - `collections.Counter`, `defaultdict`, `deque(maxlen=n)` (O(1) pops from both ends and
    bounded ring buffers), `ChainMap` (layered config/scopes without copying dicts).
- **Comprehensions:** limit to at most two `for`/filter clauses. Beyond that, an explicit
  `for` loop is easier to read and debug. Use the walrus operator (`:=`) sparingly inside
  comprehensions (`[y for x in xs if (y := parse(x)) is not None]`) to avoid calling an
  expensive function twice.

## Context managers and resource safety

- Wrap every external resource (file, socket, lock, DB transaction, temp dir, subprocess,
  scoped config override) in a context manager.
- Use `@contextlib.contextmanager` for lightweight setup/teardown:
  ```python
  @contextlib.contextmanager
  def open_atomic(path: Path) -> Iterator[IO[str]]:
      tmp_path: Path | None = None
      try:
          existing_stat = path.lstat()
      except FileNotFoundError:
          existing_stat = None
      else:
          if stat.S_ISLNK(existing_stat.st_mode):
              raise ValueError(f"refusing to atomically replace symlink: {path}")
      try:
          with tempfile.NamedTemporaryFile(
              mode="w",
              encoding="utf-8",
              dir=path.parent,
              prefix=f".{path.name}.",
              suffix=".tmp",
              delete=False,
          ) as fh:
              tmp_path = Path(fh.name)
              yield fh
              if not fh.closed:
                  fh.flush()
                  os.fsync(fh.fileno())
          if existing_stat is not None:
              tmp_stat = tmp_path.stat()
              if (existing_stat.st_uid, existing_stat.st_gid) == (
                  tmp_stat.st_uid,
                  tmp_stat.st_gid,
              ):
                  os.chmod(tmp_path, stat.S_IMODE(existing_stat.st_mode))
          os.replace(tmp_path, path)
      except BaseException:
          if tmp_path is not None:
              tmp_path.unlink(missing_ok=True)
          raise
  ```
  Notice `except BaseException:` followed by `raise`: cleanup runs even on
  `KeyboardInterrupt` or `CancelledError`, without swallowing the signal.
  `NamedTemporaryFile` creates a `0o600` private file; this helper restores mode bits only
  when owner UID and GID match (so replacing a file owned by another group never widens
  group access to the writer's primary group). `existing_stat` is a pre-write snapshot and
  does not preserve concurrent permission changes or POSIX ACLs — for multi-user,
  cross-group, or ACL-protected files, preserve ownership/ACLs explicitly or leave the
  file private (`0o600`).
- Use `contextlib.ExitStack` / `AsyncExitStack` when managing a variable number of context
  managers (e.g., opening a dynamic list of files) instead of nested manual `try`/`finally`
  lists.
- Use `contextlib.suppress(FileNotFoundError)` for intentional ignore-one-exception cleanup
  instead of `try: ... except FileNotFoundError: pass` (Ruff `SIM105`).
- Avoid `__del__`: reference cycles, interpreter shutdown ordering, and exceptions raised
  inside `__del__` make it unreliable for deterministic cleanup.

## Functions, closures, and decorators

- **Mutable default trap (`B006`):** default argument expressions execute *once* at
  `def` time, not per call. Always use `None` as the sentinel default for lists, dicts,
  sets, or dynamic objects (`datetime.now(UTC)`!).
- **Late-binding closure trap (`B023`):** inner functions and lambdas created inside a
  loop capture the loop *cell*, not its snapshot value:
  ```python
  # Bug: all callbacks print 2
  callbacks = [lambda: print(i) for i in range(3)]
  # Fix: bind eagerly with functools.partial (or a factory function)
  callbacks = [functools.partial(print, i) for i in range(3)]
  ```
- **Always decorate wrappers with `@functools.wraps(fn)`:** preserves `__name__`,
  `__doc__`, `__qualname__`, `__annotations__`, and `__wrapped__` (which `inspect`,
  `pytest`, and `pickle` rely on).
- **Avoid `@functools.lru_cache` on instance methods (`B019`):** the cache lives on the
  function object and stores `self` as a key, pinning every instance in memory until
  eviction. Use `@functools.cached_property` on instances with a `__dict__`; on slotted
  classes without `__dict__` (such as `@dataclass(frozen=True, slots=True)`),
  `cached_property` raises `TypeError` — compute the value in `__post_init__`, use a
  plain `@property`, or cache a pure module-level helper taking only hashable inputs.

## Properties, descriptors, and inheritance

- Start with plain public attributes. Convert to `@property` only when validation, lazy
  computation, or backward-compatible renaming is needed. Keep `@property` fast and free
  of I/O or surprising side effects.
- Avoid deeply nested mixins or multiple inheritance. If you must use cooperative
  multiple inheritance, call `super()` consistently in every class and accept `**kwargs`
  in `__init__` (or better: refactor to composition!).
- Prefer `__init_subclass__` or class decorators over custom metaclasses — they compose
  cleanly and don't trigger metaclass conflicts.
- Don't subclass built-in `dict`, `list`, or `str` to override hooks like `__setitem__`:
  CPython's C methods (`update`, `setdefault`, `copy`) bypass Python overrides on
  built-ins! Subclass `collections.UserDict`, `UserList`, or `UserString` (or implement
  `collections.abc.MutableMapping`) instead.

## Subtle runtime traps

- **Aliasing and shallow copies:** `list.copy()` / `dict.copy()` / `[:]` copy only the
  outer container. Mutating nested dicts/lists mutates the original. Prefer immutable
  structures (`tuple`, `frozenset`, frozen dataclasses) over defensive `copy.deepcopy`.
- **`bool` is a subclass of `int`:** `isinstance(True, int)` is `True` and `{True: 1,
  1: 2}` collapses into one key! Check `isinstance(x, bool)` *before* `isinstance(x, int)`
  when serializing or validating JSON/config values.
- **Floating-point money and decimal math:** never use binary `float` for currency or
  exact decimal arithmetic (`0.1 + 0.2 != 0.3`). Use `decimal.Decimal` (constructed from
  strings, `Decimal("0.10")`, never `Decimal(0.1)`) or integer minor units (`cents: int`).
- **`str.strip` / `lstrip` / `rstrip` take a character set, not a prefix/suffix:**
  `"testing.py".rstrip(".py")` returns `"testing"`, while `"apply.py".rstrip(".py")`
  returns `"appl"` (and `"happy.py".rstrip(".py")` returns `"ha"`)! Always use
  `str.removesuffix(".py")` and `str.removeprefix("pre_")` (3.9+; Ruff `B005`).
- **`try` / `except` / `else` / `finally`:** put only the statement(s) expected to raise
  inside `try:`; put dependent success logic in `else:` so unexpected exceptions from
  follow-up code aren't accidentally caught by `except:`.
- **Exception groups (`ExceptionGroup` / `except*`, 3.11+):** `asyncio.TaskGroup` raises
  `ExceptionGroup` when tasks fail. Catch specific sub-exceptions with `except* ValueError
  as eg:` rather than plain `except ValueError:` (which won't match inside a group).
