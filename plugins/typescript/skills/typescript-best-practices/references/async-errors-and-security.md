# Async, errors, and security hygiene

Condensed reference for structured error handling, cancellation, streams, and browser/Node
security boundaries.

## 1. Error handling patterns

### Narrow `unknown` and preserve `cause`

```ts
export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string, options?: ErrorOptions) {
    super(message, options)
    this.name = 'ApiError'
    this.status = status
  }
}

export async function fetchJson<T>(
  url: string,
  parse: (data: unknown) => T,
  init?: RequestInit,
): Promise<T> {
  const response = await fetch(url, init)
  if (!response.ok) {
    const detail = await response.text().catch(() => '')
    throw new ApiError(response.status, detail || `HTTP ${response.status}`)
  }
  let body: unknown
  try {
    body = await response.json()
  } catch (error: unknown) {
    throw new ApiError(response.status, 'Invalid JSON response', { cause: error })
  }
  return parse(body)
}
```

### Result unions for expected domain failures

Use `{ ok: true; value: T } | { ok: false; error: E }` when failure is a normal branch
callers must inspect (form validation, config parsing, protocol frame decoding):

```ts
export type Result<T, E> =
  | { readonly ok: true; readonly value: T }
  | { readonly ok: false; readonly error: E }
```

## 2. Cancellation and timeouts with `AbortSignal`

- Wire `AbortController` to every cancellable async operation (`fetch`, streams, delays).
- Combine caller cancellation with a deadline via `AbortSignal.any([signal,
  AbortSignal.timeout(5_000)])`.
- Check `signal.aborted` before and after awaits, and treat `AbortError` as expected
  cancellation rather than surfacing an error banner.

```ts
function toAbortError(reason: unknown): Error {
  if (reason instanceof Error) return reason
  const error = new Error('Aborted', { cause: reason })
  error.name = 'AbortError'
  return error
}

export function delay(ms: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(toAbortError(signal.reason))
      return
    }
    const onAbort = () => {
      clearTimeout(timer)
      reject(toAbortError(signal?.reason))
    }
    const timer = setTimeout(() => {
      signal?.removeEventListener('abort', onAbort)
      resolve()
    }, ms)
    signal?.addEventListener('abort', onAbort, { once: true })
  })
}
```

## 3. Streams (`EventSource` and `WebSocket`)

- Detach handlers (`onopen = onmessage = onerror = null`, plus `onclose = null` for
  `WebSocket`) and call `.close()` before replacing or tearing down a connection so late
  browser events cannot mutate state.
- Use capped exponential backoff (`1s -> 2s -> 4s ... -> 15s`) and reset backoff on `open`.
- Never let a single malformed frame tear down the stream unless the protocol contract
  explicitly requires failing over to a fallback transport.
- When building composite change-detection keys from stream payloads, sort copies of
  arrays (`[...xs].sort()`) and serialize tuples with `JSON.stringify([...])` so characters
  like `:` or `,` in identifiers cannot collide.

## 4. Browser and Node security hygiene

| Threat | Safe pattern | Avoid |
|---|---|---|
| XSS | React text nodes, `el.textContent`, DOMPurify when HTML is mandatory | `innerHTML`, `dangerouslySetInnerHTML` with untrusted strings |
| `javascript:` / open redirect | `new URL(raw, origin)` + check `url.protocol` (`http:`/`https:`) and `url.origin` | Passing unvalidated strings to `href`, `window.open`, or `import()` |
| Prototype pollution | `Map` / `Set`, `Object.hasOwn(obj, key)`, reject `__proto__`/`constructor`/`prototype` | Dynamic `obj[userKey] = val` on plain objects |
| Command injection (Node) | `execFile(bin, [arg1, arg2])` / `spawn(bin, args)` without shell | `exec(\`cmd ${input}\`)` or `shell: true` with user input |
| Path traversal (Node) | `const root = path.resolve(base); const target = path.resolve(root, rel); const r = path.relative(root, target)` + verify `r !== '..' && !r.startsWith('..' + path.sep) && !path.isAbsolute(r)` (and `realpath` for symlinks) | String concatenation or only checking `rel.includes('..')` |
| Weak tokens / timing leaks | `crypto.randomUUID()`, `crypto.randomBytes()`, `crypto.timingSafeEqual(a, b)` (after checking `a.byteLength === b.byteLength` or hashing both to a fixed length) | `Math.random()`, `token === expected` on server secrets |
| Client bundle leaks | Server-only env vars for secrets | Putting API keys or credentials in `VITE_*` / `NEXT_PUBLIC_*` |
