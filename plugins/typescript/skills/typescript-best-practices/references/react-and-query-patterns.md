# React and TanStack Query patterns

Condensed reference for React 19 hooks/effects, DOM-mounting lifecycles, and TanStack
Query v5 caching and recovery.

## 1. Effects and StrictMode discipline

- Compute derived values during render (with `useMemo` only when profiling or reference
  stability justifies it). Reserve `useEffect` for synchronizing with external systems
  (network streams, subscriptions, timers, imperative DOM APIs).
- Keep per-effect lifecycle flags (`let active = true`, `let needsResync = false`,
  `let lastSummaryKey: string | null = null`) as closure locals inside `useEffect` rather
  than `useRef`s that can leak stale state across React StrictMode double-mounts or
  `enabled` toggles.
- Always return a cleanup function that aborts requests, clears timers, and closes
  streams/listeners.

## 2. Callback refs for DOM-mounting effects

When an effect imperatively mounts a third-party widget, chart, or plugin bundle into a
DOM node, a plain `useRef` fails whenever an earlier `if (isPending)` or `if (isError)`
return unmounts and later remounts the host element:

- On error: the host `<section>` unmounts, but `useRef` changes don't trigger effects, so
  cleanup never runs and the bundle stays attached to a detached node.
- On recovery with identical data (TanStack Query structural sharing): React renders a
  new empty `<section>`, the effect's dependencies are unchanged, and the page stays
  blank.

Fix by storing the live host element via a callback ref:

```tsx
const [mountElement, setMountElement] = useState<HTMLElement | null>(null)

useEffect(() => {
  if (metadataQuery.isError || !metadataQuery.data || !mountElement) return
  let cancelled = false
  let cleanup: (() => void) | undefined

  void mountWidget(mountElement, metadataQuery.data)
    .then((handle) => {
      if (cancelled) {
        handle.unmount()
        return
      }
      cleanup = () => handle.unmount()
    })
    .catch((error: unknown) => {
      if (!cancelled) onMountError(error)
    })

  return () => {
    cancelled = true
    cleanup?.()
  }
}, [metadataQuery.data, metadataQuery.isError, mountElement, onMountError])

return <section ref={setMountElement} />
```

## 3. Shared streams with `useSyncExternalStore`

If multiple components observe the same SSE/WebSocket stream (especially against a server
with per-client connection limits), own the connection in a reference-counted module store
and subscribe via `useSyncExternalStore` instead of opening one socket per mounted
component. Export a test-only reset helper so tests never share connections across runs.

## 4. TanStack Query v5 recovery and invalidation

### Typed query key factories

Keep all query keys in one module so invalidations never drift from `useQuery` callers:

```ts
export const configKeys = {
  all: ['configuration'] as const,
  runtimeControl: () => [...configKeys.all, 'runtime-control'] as const
}
```

### Cancelling doomed in-flight requests on reconnect

In TanStack Query v5, `queryClient.invalidateQueries` reuses an already in-flight initial
fetch (`status === 'pending'`), even with `{ cancelRefetch: true }`. If that request is
hanging against a dying server when SSE reconnects and the query uses `retry: false`,
reusing the doomed promise drops the page into an error state.

Cancel only when fetching, then invalidate:

```ts
if (queryClient.isFetching({ queryKey: configKeys.all }) > 0) {
  void queryClient
    .cancelQueries({ queryKey: configKeys.all })
    .then(() => {
      if (active) return queryClient.invalidateQueries({ queryKey: configKeys.all })
    })
    .catch((error: unknown) => {
      if (active) onResyncError(error)
    })
} else {
  void queryClient.invalidateQueries({ queryKey: configKeys.all })
}
```

### Don't reopen dismissed interactive prompts on background reconnect

If a query triggers a modal prompt (for example unlocking an owner-control token) and the
user cancels it, record that cancellation so background SSE reconnects skip invalidating
that query until the user explicitly clicks "Retry" or unlocks.

## 5. Dirty editor drafts vs background resyncs

When an editor page keeps local draft state while background queries can refresh:

1. Sync incoming server state into the form only when `!hasUnsavedChanges`.
2. Record the baseline version **and** content hash (`draftRevisionRef`,
   `draftConfigHashRef`) when the draft is clean and right after each successful save
   (including when the user edited again while the earlier save was in flight).
3. Before applying a save — and again from cached query state after any interactive
   confirmation modal — reject the save with a clear message if the server's `config_hash`
   changed externally (e.g., hand-edited config file + process restart at the same
   revision).
4. On Revert, clear `saveError` and let the clean-sync effect adopt the latest server
   snapshot and baseline hash.
