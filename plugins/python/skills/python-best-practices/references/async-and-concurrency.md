# Async and Concurrency (digest)

Sources: Python `asyncio`, `concurrent.futures`, `concurrent.interpreters`, `threading`,
and `multiprocessing` documentation, PEP 654 (`ExceptionGroup`), PEP 703 / PEP 779
(free-threaded Python), PEP 734 (multiple interpreters), and Ruff's `ASYNC` / `RUF006`
rules. Read this when writing concurrent I/O, background tasks, thread pools, or
multiprocessing code.

## Choosing the concurrency model

| Workload | Model | Why |
|---|---|---|
| Many concurrent network sockets / HTTP / DB calls | `asyncio` | Cooperative multitasking, minimal memory per task, explicit yield points (`await`) |
| Blocking third-party SDKs, moderate I/O fan-out | `ThreadPoolExecutor` | Works with sync libraries; low overhead; no async coloring required |
| Pure-Python CPU-bound work (standard GIL build) | `ProcessPoolExecutor` or `InterpreterPoolExecutor` (3.14+) | Threads serialize on the GIL; subinterpreters (PEP 734) avoid full process-spawn overhead when isolation fits |
| CPU-bound work on free-threaded Python (3.13t / 3.14t+) | `ThreadPoolExecutor` | Shared memory without pickling; guard shared mutable state with locks |

Don't reach for `asyncio` by default if a script only makes a handful of sequential calls
or wraps synchronous libraries — a plain `ThreadPoolExecutor` is simpler and avoids
async/sync coloring issues.

## Structured concurrency (`asyncio`)

### Prefer `TaskGroup` (3.11+) over `gather` and loose tasks

```python
async def fetch_all(urls: Sequence[str], client: AsyncClient) -> list[bytes]:
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(fetch_one(url, client)) for url in urls]
    return [t.result() for t in tasks]
```

- When any task raises an exception other than `asyncio.CancelledError`, `TaskGroup`
  cancels sibling tasks, waits for their cleanup to finish, and raises an `ExceptionGroup`
  so no background task leaks past the `async with` block. (A child cancelling itself does
  not cancel siblings or produce an `ExceptionGroup` on its own.)
- If you only want partial results (e.g., best-effort fan-out), catch expected errors
  *inside* the worker coroutine and return a typed result/error object rather than relying
  on `asyncio.gather(..., return_exceptions=True)` (which loses type narrowing).

### Never drop references to `asyncio.create_task` (`RUF006`)

The event loop holds only a **weak reference** to scheduled tasks. A task not referenced
anywhere can be garbage-collected mid-execution:

```python
background_tasks: set[asyncio.Task[None]] = set()

task = asyncio.create_task(send_metric(event))
background_tasks.add(task)
task.add_done_callback(background_tasks.discard)
```

Even better, scope long-lived background tasks inside a top-level `TaskGroup` owned by
the application's lifespan (e.g., ASGI lifespan or CLI runner) — and signal a shutdown
`asyncio.Event` or explicitly cancel those tasks before exiting the `async with` block,
because normal `TaskGroup` exit waits indefinitely for still-running tasks.

### Never block the event loop (`ASYNC210`–`ASYNC251`)

One blocking call stalls every coroutine on that event loop (starving heartbeats,
timeouts, and other connections):

- Don't call `time.sleep(...)` -> `await asyncio.sleep(...)` (`ASYNC251`).
- Don't call `requests` / `urllib` / sync `httpx` -> `httpx.AsyncClient` / `aiohttp`
  (`ASYNC210`, `ASYNC212`).
- Don't call `subprocess.run(...)` -> `await asyncio.create_subprocess_exec(...)`
  (`ASYNC220`, `ASYNC221`).
- Don't run heavy CPU loops or blocking disk/C calls inline -> offload with
  `await asyncio.to_thread(blocking_fn, *args)` (for blocking I/O or GIL-releasing C/Rust
  code) or `loop.run_in_executor(process_pool, cpu_fn, *args)`.
- Watch out for synchronous file I/O (`open`, `Path.read_bytes`) on network filesystems or
  large files (`ASYNC230`, `ASYNC240`): offload via `asyncio.to_thread` or `aiofiles`.

### Timeouts, cancellation, and cleanup

- **Bound external waits** with `asyncio.timeout(seconds)` (3.11+; `asyncio.wait_for` on
  3.10):
  ```python
  async with asyncio.timeout(10.0):
      response = await client.get(url)
  ```
  It raises standard `TimeoutError` (unified with `asyncio.TimeoutError` in 3.11+).
  Callers supporting Python 3.10 with `asyncio.wait_for` must catch `asyncio.TimeoutError`,
  which is not a subclass of built-in `TimeoutError` on 3.10.
- **Respect `asyncio.CancelledError`:** `CancelledError` inherits from `BaseException`
  (since 3.8), so `except Exception:` won't catch it — but `except BaseException:` WILL.
  If you catch `CancelledError` to roll back state or log teardown, **always re-raise it**
  unless you are implementing a structured cancellation boundary.
- **Avoid `asyncio.shield` surprises:** `shield` prevents the inner coroutine from being
  cancelled when the *outer* await is cancelled, leaving the inner task detached and
  untracked if you don't retain a reference and await/cancel it on shutdown.
- **Bound concurrency with `asyncio.Semaphore`:** never spawn 10,000 unbounded HTTP
  requests at once; gate them through `async with sem:` or a bounded worker pool pulling
  from `asyncio.Queue(maxsize=...)` (backpressure!).
- **Deterministic async generator cleanup:** always wrap async generators holding sockets,
  locks, or cursors in `async with contextlib.aclosing(stream):` so breaking early runs
  their `finally` clause immediately rather than deferring to GC (which may run after the
  event loop is already closed).

### Library boundaries and event-loop ownership

- Libraries provide `async def` APIs and accept injected async clients/sessions (or expose
  an `async with Client() as client:` lifecycle). Never call `asyncio.run()` inside a
  library function — callers already inside an event loop (FastAPI, pytest-asyncio,
  Jupyter) will crash with `RuntimeError: asyncio.run() cannot be called from a running
  event loop`.
- Don't bind `asyncio.Lock()`, `asyncio.Event()`, or `asyncio.Queue()` at module import
  time (or in `__init__` before a loop is running if supporting Python 3.10); create
  loop-bound primitives inside async setup or lazily when needed.
- **Cross-thread wakeups:** from a worker thread (or native FFI callback), schedule work
  on an event loop ONLY via `loop.call_soon_threadsafe(...)` or
  `asyncio.run_coroutine_threadsafe(coro, loop)` — standard `asyncio` objects are NOT
  thread-safe.

## Threading and multiprocessing

- **Prefer `concurrent.futures` over raw `threading.Thread` / `multiprocessing.Process`:**
  `ThreadPoolExecutor` / `ProcessPoolExecutor` as context managers automatically join
  workers, propagate exceptions through `Future.result()`, and limit worker count.
- **Message passing beats shared mutable state:** communicate across threads with
  `queue.Queue(maxsize=...)` (bounded for backpressure, use a sentinel object like
  `_STOP = object()` to signal shutdown cleanly).
- **Locking discipline:**
  - Always use `with lock:` (never bare `acquire()`/`release()`).
  - Keep critical sections tiny; never call user callbacks or perform network/disk I/O
    while holding a lock.
  - If two locks must be acquired together, enforce one global acquisition order to
    prevent deadlocks.
  - Prefer `threading.Lock` over `RLock` unless re-entrancy is genuinely part of the
    design (`RLock` hides accidental re-entrant invariant breaks).
- **Avoid `fork` in multithreaded processes:** calling `os.fork()` (the old Linux
  `multiprocessing` default) copies only the calling thread; any lock held by another
  thread stays locked forever in the child, causing mysterious deadlocks. Explicitly use
  `multiprocessing.get_context("spawn")` or `"forkserver"` (Linux's default in Python
  3.14+).
- **Free-threaded Python (3.13t / 3.14t, PEP 703):** never rely on the GIL to make
  compound operations (`d[k] = d.get(k, 0) + 1`, lazy singleton init) atomic. Guard shared
  mutable state explicitly with `threading.Lock` regardless of GIL mode.
- **Never ignore worker exceptions:** if using `executor.submit(...)`, collect every
  `Future` and call `.result()` (or attach a done callback that logs errors) so failures
  never vanish silently.
