# Typing and Data Modeling (digest)

Sources: Python Typing Specification (https://typing.python.org/en/latest/spec/), PEPs
484, 544, 561, 585, 586, 589, 591, 593, 604, 612, 613, 647, 649, 655, 661, 673, 675, 681,
692, 695, 696, 698, 702, 705, 728, 742, 747, 749, and 814. Read this when designing typed
APIs, generics, protocols, dataclasses, or configuring `pyright` and `mypy`.

## Version matrix for typing & data-modeling features

Check `requires-python` in `pyproject.toml` before picking syntax. Note that
`from __future__ import annotations` only defers annotation evaluation — it does **not**
supply runtime names, runtime generic expressions (like base classes or `isinstance`), or
stdlib features on older interpreters:

| Version | Key additions | Backport / compatibility note |
|---|---|---|
| 3.9 | Built-in generics (`list[int]`, `collections.abc.Sequence[T]`, PEP 585), `Annotated` (PEP 593) | `typing_extensions.Annotated`; runtime `list[int]` requires 3.9+ (annotations-only works on 3.8 with `__future__`) |
| 3.10 | Union operator `X \| Y` (PEP 604), `ParamSpec` (PEP 612), `TypeAlias`, `TypeGuard`, `@dataclass(slots=True, kw_only=True)` | `typing_extensions` for `ParamSpec`, `TypeAlias`, `TypeGuard`; `slots`/`kw_only` require 3.10+ (no backport) |
| 3.11 | `Self` (PEP 673), `Never` / `assert_never`, `Required` / `NotRequired` (PEP 655), `LiteralString` (PEP 675), `dataclass_transform`, `enum.StrEnum` | `typing_extensions` for all typing symbols; `enum.StrEnum` requires 3.11+ (not in `typing_extensions`) |
| 3.12 | PEP 695 syntax (`def f[T](x: T) -> T`, `class Box[T]`, `type Alias = ...`), `@override` (PEP 698), `Unpack[TypedDict]` for `**kwargs` (PEP 692) | `TypeVar` + `typing_extensions.override` / `Unpack` |
| 3.13 | `TypeIs` (PEP 742), `ReadOnly` on `TypedDict` (PEP 705), type-parameter defaults (PEP 696), `@warnings.deprecated` (PEP 702) | `typing_extensions` (`TypeIs`, `ReadOnly`, `TypeVar(default=...)`, `deprecated`) |
| 3.14 | Deferred evaluation of annotations by default (PEP 649 / 749) + `annotationlib` | `from __future__ import annotations` on <3.14; drop it on 3.14+ after checking runtime annotation consumers (reading `__annotations__` evaluates `TYPE_CHECKING`-only names unless using `annotationlib.Format.STRING`) |
| 3.15 | `TypedDict(..., extra_items=T)` (PEP 728), `TypeForm` (PEP 747), built-in `frozendict` (PEP 814), built-in `sentinel()` (PEP 661) | `typing_extensions` for `TypedDict` `extra_items` / `TypeForm`; `frozendict` and `sentinel()` require 3.15+ |

## Variance: why read-only ABCs matter

- **Invariant:** `list[T]`, `dict[K, V]`, `set[T]`. If `fn` accepts `list[Animal]`, you
  cannot pass `list[Dog]`, because `fn` could legally append a `Cat`.
- **Covariant:** `Sequence[T]`, `Mapping[K, V]` (in `V`), `frozendict[K, V]` (in `V`
  only; `K` is invariant, 3.15+), `Iterable[T]`, `Iterator[T]`,
  `collections.abc.Set[T]`, `tuple[T, ...]`. Because they are read-only, `list[Dog]` IS a
  valid `Sequence[Animal]`.
- **Contravariant:** `Callable[[Arg], Ret]` is contravariant in `Arg` and covariant in
  `Ret` — a callback expecting `Animal` can safely handle a `Dog`.
- **Rule of thumb:** accept `Sequence` / `Mapping` / `Iterable` / `Collection` in
  parameters; return concrete `list` / `dict` / `tuple` (or `Iterator` for streaming).
  Take `list[T]` or `MutableMapping[K, V]` only when the function mutates the caller's
  container.

## Choosing the right data container

| Need | Best tool | Notes |
|---|---|---|
| Domain value object | `@dataclass(frozen=True, slots=True)` | Shallow immutability and low memory; hashable only if every field is immutable & hashable (use `tuple`, `frozenset`, or 3.15's `frozendict` with hashable values, not `list`/`dict`) |
| Immutable hashable mapping | `frozendict` (3.15+) or `tuple[tuple[K, V], ...]` (<3.15) | `frozendict` (PEP 814) is immutable, and hashable when all its values are also hashable (`frozendict(x=[])` raises `TypeError` on `hash()`); `types.MappingProxyType` is a read-only view, not hashable |
| Stateful entity / accumulator | `@dataclass(slots=True)` | Mutate intentionally; avoid hashing (`eq=True` makes it unhashable automatically) |
| Lightweight fixed positional tuple | `NamedTuple` | Unpacks like a tuple, zero attr-dict overhead, immutable |
| JSON / dict shape you don't wrap | `TypedDict` (`total=True` + `NotRequired` / `ReadOnly` / `extra_items`) | Zero runtime cost; preserves plain `dict` interop (`extra_items` in 3.15+, PEP 728) |
| Untrusted external JSON / config | `pydantic.BaseModel` or `msgspec.Struct` | Validates & coerces at the boundary: `pydantic.BaseModel` on construction; `msgspec.Struct` only via `msgspec.json.decode(..., type=...)` or `msgspec.convert(...)` (direct `MyStruct(**data)` does not validate). Convert to domain types if library-agnostic |
| Closed set of string/int constants | `enum.StrEnum` / `enum.IntEnum` / `enum.Enum` | Exhaustive `match`, clear `repr`, no typos |
| Small fixed keyword options | `Literal["json", "toml"]` | Avoids forcing callers to import an enum |
| Missing-argument placeholder when `None` is valid | `sentinel("MISSING")` (3.15+) or single-member `Enum` | Built-in `sentinel()` (PEP 661) gives clean `repr`, copy identity, and type-checker support without `_MISSING = object()` hacks; pickle identity requires binding it under its matching name in an importable module or class scope |
| Distinct IDs / units (zero cost) | `NewType("UserId", int)` | Static-only; wrap in frozen dataclass if runtime validation is needed |

### Dataclass best practices

- Default to `@dataclass(frozen=True, slots=True)`. Add `kw_only=True` when a dataclass
  has more than 3-4 fields or optional flags, so callers name fields explicitly and
  fields can be reordered safely without breaking positional callers.
- Use `field(default_factory=list)` (or `tuple[str, ...] = ()` on frozen dataclasses) —
  never mutable defaults.
- Enforce invariants in `__post_init__`:
  ```python
  @dataclass(frozen=True, slots=True)
  class Port:
      value: int

      def __post_init__(self) -> None:
          if not 1 <= self.value <= 65535:
              raise ValueError(f"port out of range: {self.value}")
  ```
- Use `field(repr=False)` on tokens/passwords to keep them out of generated `__repr__`
  output — note that this only affects `__repr__` and does **not** protect values logged
  directly or serialized via `dataclasses.asdict()`; redact explicitly (or wrap secrets in
  a dedicated type) on those output paths.
- Update frozen dataclasses cleanly with `dataclasses.replace(obj, field=new_val)`.

## `Protocol` vs `abc.ABC`

- **Prefer `typing.Protocol`** for consumer-defined interfaces (structural subtyping /
  static duck typing):
  ```python
  class Clock(Protocol):
      def now(self) -> datetime: ...
  ```
  Providers don't need to import or inherit from `Clock`; fakes in tests just implement
  `now()`. Keep protocols small (1-3 methods).
- **Use `abc.ABC` + `@abstractmethod`** when you want shared concrete helper methods
  built on abstract hooks (template method pattern), or when nominal `isinstance` checks
  matter. Avoid `@runtime_checkable` on `Protocol` unless needed — it checks only
  attribute/method existence, NOT signatures!
- Mark overridden methods with `@override` (PEP 698, 3.12+) so renaming a base method
  flags stale subclasses immediately.

## Generics, `ParamSpec`, and narrowing

- **PEP 695 (3.12+)** infers variance automatically and eliminates top-level `TypeVar`
  boilerplate:
  ```python
  def first[T](items: Sequence[T]) -> T | None:
      return items[0] if items else None
  ```
- **Preserve wrapper signatures with `ParamSpec` (PEP 612):** decorators should never erase
  their wrapped function's signature with `Callable[..., Any]`:
  ```python
  def logged[**P, R](fn: Callable[P, R]) -> Callable[P, R]:
      @functools.wraps(fn)
      def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
          return fn(*args, **kwargs)
      return wrapper
  ```
- **Prefer `TypeIs` (PEP 742, 3.13+) over `TypeGuard` (PEP 647)** for custom type
  narrowing predicates: `TypeIs[T]` narrows *both* the `if` and `else` branches
  (symmetric, like `isinstance`), whereas `TypeGuard[T]` only narrows the `if` branch and
  can accidentally widen a union.
- **Exhaustiveness checking with `assert_never`:** pair `match` or `if`/`elif` chains over
  enums, `Literal`s, or discriminated unions with `assert_never(x)` (from `typing`). When
  a new variant is added later, `pyright` and `mypy` immediately flag every unhandled site.
- **Avoid `object` vs `Any` confusion:** `Any` disables type checking in *both* directions
  (silently assignable to `int`, `str`, anything). `object` accepts any value safely and
  forces you to narrow before using attributes or operations.
- **Overloads (`@overload`):** use `@overload` when return type depends on an argument's
  type or a `Literal` flag (e.g., `mode: Literal["r"] -> str` vs `mode: Literal["rb"] ->
  bytes`). Keep the implementation signature general and un-decorated last.

## `pyright` vs `mypy`

Both are excellent; know their defaults so code passes cleanly under either:

- **`pyright` (and `basedpyright`):** fast, strong narrowing, checks unannotated function
  bodies in `standard` mode, supports per-directory `strict = ["src/pkg"]` alongside
  `typeCheckingMode = "standard"` for `tests/`. Enable `reportMatchNotExhaustive = "error"`,
  `reportUnusedImport = "error"`, `reportUnusedVariable = "error"`, and
  `reportUnnecessaryCast = "error"`.
- **`mypy --strict`:** checks `--disallow-untyped-defs`, `--warn-return-any`,
  `--warn-unused-ignores`, `--no-implicit-optional`, `--strict-equality`. Watch for
  plugins (e.g., `pydantic.mypy`) if a project uses heavy metaprogramming.
- **Public libraries:** ship an empty `py.typed` marker inside the package directory
  (PEP 561) and test with both `pyright` strict and `mypy --strict` in CI so downstream
  users on either checker hit zero spurious errors.
- **Suppression syntax:** prefer `# type: ignore[error-code]` (understood by mypy and
  pyright when codes align) or `# pyright: ignore[reportX]` when pyright-specific, always
  with a brief justification comment. Enable unused-ignore reporting so stale suppressions
  get cleaned up.
