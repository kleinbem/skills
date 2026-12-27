# Testing with Vitest, Testing Library, and Playwright

Condensed reference for fast, deterministic, mutation-resistant TypeScript tests.

## 1. Hermetic setup and teardown

Reset every shared resource in `beforeEach` / `afterEach` so test order never matters:

```ts
beforeEach(() => {
  vi.useFakeTimers()
  setOwnerControlCredential(null)
  document.body.replaceChildren()
  vi.stubGlobal('EventSource', FakeEventSource)
})

afterEach(() => {
  vi.useRealTimers()
  setOwnerControlCredential(null)
  document.body.replaceChildren()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})
```

Always create a fresh `new QueryClient({ defaultOptions: { queries: { retry: false } } })`
per test instead of sharing a module-level singleton client.

## 2. Fake timers with async React and TanStack Query

When `vi.useFakeTimers()` is active, a plain `await Promise.resolve()` often misses
scheduled observer flushes in TanStack Query and React 19. Use async timer advancement
inside `act`:

```ts
await act(async () => {
  await vi.advanceTimersByTimeAsync(0)
})
expect(result.current.isError).toBe(true)

await act(async () => {
  FakeEventSource.instances[0].emitError()
  await vi.advanceTimersByTimeAsync(1000)
  FakeEventSource.instances[1].emitOpen()
  await vi.advanceTimersByTimeAsync(0)
})
expect(result.current.isError).toBe(false)
```

## 3. Mutation-resistant test design

Spying that a function was called is necessary but not sufficient. Ask: *"If I delete or
break one line in the implementation, which test goes red?"*

- **Order invariance:** always pass at least two distinct elements (`['a', 'b']` vs
  `['b', 'a']`). A one-element list passes even if `.sort()` is deleted.
- **Composite keys and filters:** test every tracked field and every `||` clause
  individually with `it.each` (for example, a peer carrying *only* `available_models` and
  no other lists), plus negative tests proving irrelevant inputs (telemetry ticks,
  model-less clients, malformed JSON) cause zero work.
- **End-to-end cache behavior:** pair spy checks with real `useQuery` tests proving
  TanStack Query actually transitions from error/pending to recovered data (this catches
  subtle library behavior like `invalidateQueries` reusing a pending initial promise).
- **In-flight concurrency:** test editing a form while an earlier save promise is still
  pending, then saving a second time after the first resolves.
- **Error recovery:** verify both that the conflict alert appears when blocked *and* that
  it stays cleared after Revert + a fresh edit.

## 4. Testing Library best practices

- Query by user-visible semantics in priority order: `getByRole`, `getByLabelText`,
  `getByText`, and `getByTestId` only as a last resort.
- Prefer `userEvent.setup()` over raw `fireEvent` for realistic focus/click/keyboard
  sequences, except when using fake timers where `fireEvent` or `userEvent.setup({
  advanceTimers: vi.advanceTimersByTime })` avoids hangs.
- Scope queries inside sections (`within(dialog).getByRole('button', { name: 'Save' })`)
  so ambiguous buttons never pass by accident.

## 5. Playwright live-backend verification

Unit tests with mocked `fetch`/`EventSource` cannot catch real HTTP framing, reverse-proxy
buffering, default `DataMode` differences between dev and production builds, or real
backend process restarts. For fixes spanning browser + server:

- Spin up the real backend binary in a temporary `HOME`/data directory on ephemeral ports.
- Assert observable DOM changes **and** persisted server-side state on disk (e.g., reading
  `config.toml` after blocked saves and successful saves).
- Clean up browser, dev server, backend process, and temp directories in a `finally` block.
