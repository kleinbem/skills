---
name: python-review
description: >-
  Review Python code (a package, module, .py file, diff or PR) for correctness, cohesion,
  coupling, typing, error handling and idiom: a prioritized report citing rules and concrete
  fixes. Use whenever asked to review, audit, critique or check Python, even without "review".
---

# Python review

Review Python code against `python-best-practices` and clean software design (cohesion,
low coupling, dependency injection, explicit domain types) and report what to change. The
output is a review, not a rewrite: the reader decides what to fix. Only rewrite code when
the user asks for that.

## 1. Decide the scope

- **What to read.** Review what the user pointed at: a file, module, package, or diff. For
  a diff, review the changed lines and the call sites or contracts they affect, not the
  entire repository.
- **Library or application.** Check for `pyproject.toml`, public `__all__`, or external
  callers. Public libraries follow API, typing, `__all__`, and deprecation rules strictly.
  Applications and scripts favor directness: concrete types, flat modules, and no
  speculative abstractions. State which you assumed at the top of the report.
- **Python floor**, from `requires-python` in `pyproject.toml` (or CI workflows), so you
  only recommend stdlib and typing features the project can use.

## 2. Run the tools first, if you can

If the project defines a check command (`just`, `make`, `nox`, `tox`, or CI script), run
it; otherwise run the available subset from the project root and fold the findings into
the report:

```bash
ruff format --check .
ruff check .
pyright          # or: mypy --strict src
pytest           # or: python3 -m unittest discover
```

Group repeated lint or type errors into one finding instead of pasting raw tool output.
Drop hits that the project's own config explicitly allows unless they mask a real bug. If
the tools are unavailable in the environment, state that and review by reading.

## 3. What to look for, in priority order

Work through these categories in order. Lead with real bugs and structural defects.

**Correctness, concurrency, and security**

- **Silent bugs:** mutable default arguments (`def f(x=[])`), late-binding loop closures,
  `is`/`==` confusion on values, floating-point or `bool`-is-`int` traps (`isinstance(True,
  int)`), or partial state mutations before validation raises.
- **File and subprocess hazards:** `shell=True`, untrusted command interpolation,
  non-atomic writes that truncate or delete existing artifacts before replacement commits,
  symlink races (`O_NOFOLLOW` / `is_symlink()` TOCTOU), `pickle.loads` / `yaml.load` on
  untrusted data, or missing `encoding="utf-8"` / `UnicodeDecodeError` handling.
- **Resource and async lifecycle:** unclosed files/sockets/subprocesses lacking `with`,
  blocking I/O inside `async def`, fire-and-forget `asyncio.create_task` without keeping
  a reference, swallowing `asyncio.CancelledError`, or unguarded shared mutable state.

**Design: cohesion, coupling, and dependency injection**

- **Low cohesion / god functions:** functions or classes that mix CLI parsing, config
  validation, filesystem/network I/O, and domain rules in one block. Split into focused
  helpers with a single clear responsibility; keep orchestration readable top-to-bottom.
- **Tight coupling to side effects:** domain logic that hard-codes subprocesses, HTTP
  clients, clocks, or global singletons instead of accepting a small `Protocol` or
  callable parameter. Inject dependencies at the boundary so logic tests run without
  monkeypatching internals.
- **Inheritance over composition:** deep class hierarchies, mixins, or `Manager` /
  `Helper` / `Util` classes where plain functions, modules, composition, or a structural
  `Protocol` is simpler and clearer.
- **Leaky data shapes (primitive obsession):** `dict[str, Any]` or positional tuples passed
  across internal functions instead of validating once at the boundary into a frozen
  `@dataclass(slots=True)` or `StrEnum`.
- **Boolean mode flags:** `flag: bool` parameters that switch behavior inside a function
  where an explicit `StrEnum` or two named functions make call sites self-documenting.

**Typing and data modeling**

- **Boundary annotations:** missing parameter or return annotations (`-> None`) on
  module/public functions, or `Any` leaking past the JSON/env/FFI boundary parser.
- **Unrepresentable invalid states:** optional-field soup ("field A is required only when
  mode is B") where a discriminated union, `@dataclass(frozen=True, slots=True)` with
  `__post_init__`, or factory constructor enforces the invariant once.
- **Variance and mutability:** accepting invariant `list[T]` or `dict[K, V]` when
  `collections.abc.Sequence[T]` or `Mapping[K, V]` fits; mutating caller-owned containers.
- **Type-checker escapes:** bare `# type: ignore`, unjustified `cast(...)`, or bare
  `# noqa` without a specific error code and short reason.

**Error handling and API contracts**

- **Swallowed or blurred failures:** bare `except:`, `except Exception:` that hides bugs
  without re-raising or narrowing, or `raise DomainError(...)` without `from exc`.
- **Sentinel returns on failure:** returning `None`, `False`, or `""` to signal an error
  when callers can confuse it with a valid empty result; prefer a specific exception or
  explicit result type.
- **Public library boundaries:** missing `__all__`, missing `py.typed`, leaking
  third-party types in public signatures, or undocumented breaking changes.

**Idiom, modernity, and tests**

- **Outdated idioms:** `typing.List`/`Dict`/`Optional`, `os.path`, or hand-rolled loops
  where the project's Python floor supports built-in generics, `X | None`, `pathlib.Path`,
  `StrEnum`, `tomllib`, or comprehensions.
- **Fragile or missing tests:** logic and error branches with no tests, tests coupled to
  private helpers or deep mocks instead of testing behavior through injected seams, or
  tests that pass trivially without asserting outputs/invariants.

Consult `python-best-practices` and its `references/` folder when a finding needs the full
rule or Python-version detail.

## 4. Write the report

Use this structure:

~~~markdown
# Python review: <what was reviewed>

<One paragraph: what the code does, library or application, Python floor, overall verdict,
and the single most important thing to fix. Say which tools (ruff, pyright/mypy, tests)
were run.>

## Must fix
### 1. <Short title> (`src/pkg/file.py:42`)
**Rule:** <rule name and source, e.g. "Validate at the boundary into typed domain models
(python-best-practices / ArjanCodes design)">
**Problem:** <what is wrong and the concrete consequence, one or two sentences>
**Fix:**
```python
<the smallest code change that fixes it>
```

## Should fix
### 2. ...

## Consider
### 3. ...

## What's already good
- <2 to 4 specific things the code does well>
~~~

How to sort findings:

- **Must fix** means a bug, data-loss/corruption risk, security issue, race, or breaking
  public API mistake.
- **Should fix** means working code with real maintainability or testability cost: tight
  coupling, low cohesion, `dict[str, Any]` leaking through core logic, weak error
  handling, or missing boundary tests.
- **Consider** means naming, minor modernity cleanups, and polish.

Rules for each finding:

- **Cite a location** as `file:line` (`whole file` when no single line applies) and cite
  the rule with its source (PEP number, Ruff rule code, Python Typing Specification,
  *Effective Python* / *Fluent Python*, `python-best-practices`, or design principle such
  as cohesion/coupling/DI).
- **Show the fix as minimal code**, limited to the lines or signature that change.
- **Group repeats** into one finding listing the affected lines.
- **Respect documented trade-offs:** classify deliberate quirks under Consider with the
  trade-off, unless they introduce a reachable bug or security hole (Must fix).
- **Keep it proportionate:** five to ten high-signal findings for a short module or PR;
  do not bury a real bug in style nits.
- **"What's already good" is required** so the author knows which patterns to keep.

## 5. Offer the lints

If the project lacks Ruff or strict type-checking config in `pyproject.toml`, close by
suggesting the two-tier Ruff + `pyright`/`mypy --strict` setup from
`python-best-practices`, naming two or three findings from this review it would catch
automatically.
