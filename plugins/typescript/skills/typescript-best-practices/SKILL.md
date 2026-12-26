---
name: typescript-best-practices
description: >-
  Idiomatic, robust TypeScript. Use whenever you write, review, refactor, debug or explain
  TypeScript, even unasked: .ts/.tsx files, tsconfig.json, types, narrowing, async, error
  handling, React hooks/effects, TanStack Query, Vitest, Playwright, ESLint, Biome.
---

# TypeScript best practices

Distilled from the TypeScript Handbook, *Effective TypeScript*, the Google TypeScript Style
Guide, `typescript-eslint` strict rules, and React/TanStack Query/Vitest production
patterns, with focused digests and copy-ready configs in `references/`. Where guides
disagree, this file says which to follow and why.

## 1. Mindset

- **Write TypeScript-shaped code.** Favor plain functions, modules, discriminated unions,
  and structural interfaces over Java/C#-style class hierarchies, `Manager`/`Helper`/`Util`
  wrappers, or nominal OOP ceremony. Let inference work on locals and reserve explicit
  annotations for boundaries.
- **Types vanish at runtime.** TypeScript checks shapes only at compile time. Never trust
  an interface or `as T` cast across an HTTP, WebSocket, SSE, IPC, storage, or FFI
  boundary: inspect the actual producer/serializer (Rust, Python, Go, OpenAPI) or validate
  with a schema/type guard at the edge before converting into domain types.
- **Make invalid states unrepresentable.** Replace bags of optional fields and boolean
  flag pairs with discriminated unions, branded IDs/units, and `readonly` data. Enforce
  exhaustive branching with `never` checks so adding a variant becomes a compile error.
- **Application code is not library code.** Public packages follow strict exported
  signatures, `package.json` `exports`, declaration emission, and semver discipline.
  Application code should stay direct: concrete types, flat modules, and no speculative
  generics.
- **Let the tools do the work.** Prettier or Biome owns formatting, ESLint
  (`typescript-eslint` type-aware rules) or Biome owns lints, `tsc --noEmit` / `tsc -b`
  owns type safety, and Vitest/Playwright own behavior. Spend attention on data modeling
  and lifecycles.

## 2. Before you hand back code

If the repository defines a validation script (for example `pnpm run validate`, `just`, or
`npm run check`), run it and fix everything it reports. Otherwise run:

```bash
pnpm exec tsc --noEmit           # or: pnpm exec tsc -b --pretty false
pnpm exec eslint . --max-warnings=0
pnpm exec prettier . --check     # or: pnpm exec biome check .
pnpm exec vitest run
```

- Fix lint and type errors instead of suppressing them. When a suppression is genuinely
  needed for one line, name the exact rule and explain why:
  `// eslint-disable-next-line @typescript-eslint/no-unsafe-assignment -- validated above`
  or `// @ts-expect-error -- testing invalid caller input`. Prefer `@ts-expect-error` over
  `@ts-ignore`: it fails when the underlying error disappears so stale suppressions get
  cleaned up. Avoid bare `eslint-disable`, file-wide disables, or `as any`.
- Keep one formatter and one linter per repo. Don't layer Prettier over Biome formatting
  or mix conflicting ESLint formatting rules with Prettier (`eslint-config-prettier` turns
  off style rules that fight Prettier).
- Configure `tsconfig.json` and lints in two tiers (templates in
  [`references/tsconfig-linting-and-packaging.md`](references/tsconfig-linting-and-packaging.md)):
  - **Baseline (all projects):** `strict: true`, `noUncheckedIndexedAccess: true`,
    `noImplicitOverride: true`, `verbatimModuleSyntax: true`, `isolatedModules: true`,
    `noFallthroughCasesInSwitch: true`, plus `typescript-eslint`'s
    `recommendedTypeChecked` (or Biome recommended + `noExplicitAny`).
  - **Strict (public libraries and core packages):** add `exactOptionalPropertyTypes: true`,
    `noPropertyAccessFromIndexSignature: true`, `declaration: true`,
    `declarationMap: true`, `erasableSyntaxOnly: true` (TS 5.8+, Node type-stripping safe),
    and `typescript-eslint`'s `strictTypeChecked`.

## 3. Prefer modern TypeScript and ECMAScript

Match the project's `tsconfig.json` (`target`, `lib`, `moduleResolution`) and TypeScript
version, and reach for the modern idioms they unlock:

| Prefer (modern) | Floor | Over (legacy) |
|---|---|---|
| `as const` objects + union types | all | `enum` (emits runtime code; breaks `erasableSyntaxOnly`) |
| `import type { Foo }` + `verbatimModuleSyntax` | TS 5.0+ | mixed value/type imports relying on elision |
| `satisfies Config` | TS 4.9+ | `const cfg: Config = ...` (widens) or `as Config` (unsound) |
| `function f<const T>(x: T)` | TS 5.0+ | forcing callers to write `as const` |
| `Array.prototype.toSorted` / `toReversed` / `with` (or `[...xs].sort()`) | ES2023 | mutating `.sort()` / `.reverse()` on inputs or state |
| `Object.hasOwn(obj, key)` | ES2022 | `obj.hasOwnProperty(key)` or `key in obj` |
| `new Error("msg", { cause: err })` | ES2022 | stringifying `err` and losing the stack/cause chain |
| `AbortSignal.timeout(ms)` / `AbortSignal.any([...])` | Node 20+ / modern browsers | manual `setTimeout` + `AbortController` boilerplate |
| `Promise.withResolvers<T>()` | ES2024 | `let resolve!; new Promise(r => (resolve = r))` |
| `using` / `await using` (`Symbol.dispose`) | TS 5.2+ (when runtime/polyfill supports) | manual `try`/`finally` for disposable handles |
| `erasableSyntaxOnly: true` (no parameter properties, namespaces, enums) | TS 5.8+ | TS-only runtime emit syntax incompatible with native stripping |
| `moduleResolution: "bundler"` (apps) / `"nodenext"` (Node ESM) | TS 5.0+ | legacy `"node"` (`node10`) resolution |

## 4. Types, narrowing, and data modeling

### Eliminate `any` and unsound assertions

- **Use `unknown`, never `any`.** Narrow `unknown` with `typeof`, `Array.isArray`,
  `instanceof`, `in`, or a user-defined type predicate (`function isRecord(v: unknown):
  v is Record<string, unknown>`). Reserve `any` only for narrow low-level generic plumbing
  inside a well-typed helper where the type system genuinely cannot express the relation.
- **Treat `as T` and `!` as unsafe escape hatches.** Every `as T` silences the compiler
  without checking runtime reality. Prefer type narrowing, `satisfies`, or a boundary
  parser (Zod, Valibot, or a hand-written guard). Never double-cast (`x as unknown as T`)
  without a comment proving why the runtime shape is guaranteed.
- **Verify wire types against the actual producer.** When consuming JSON from a Rust,
  Python, Go, or external API, check the real serializer (for example `serde` structs)
  rather than trusting an existing `.d.ts` or `types.ts` file. Fix stale wire interfaces at
  their declaration instead of piling local adapter casts on top.

### Model the domain with types

- **Discriminated unions over optional-field bags.** Model mutually exclusive states with
  a literal tag (`kind`, `status`, `type`) and check exhaustiveness with `never`:

  ```ts
  type LoadState<T> =
    | { readonly kind: 'idle' }
    | { readonly kind: 'loading' }
    | { readonly kind: 'ready'; readonly data: T }
    | { readonly kind: 'error'; readonly message: string }

  function assertNever(value: never): never {
    throw new Error(`Unhandled variant: ${String(value)}`)
  }
  ```

- **Branded types for semantic distinctions:** `type NodeId = string & { readonly __brand: 'NodeId' }`
  prevents swapping two `string` or `number` arguments at zero runtime cost. Construct
  branded values only through validating parser functions at boundaries.
- **Prefer `readonly` on inputs and state:** take `readonly T[]` (or `ReadonlyArray<T>`)
  and `Readonly<T>` on parameters that should not be mutated. Never mutate incoming props,
  React state, or TanStack Query cache payloads in place.
- **`type` vs `interface`:** use `interface` for object shapes meant to be implemented or
  declaration-merged; use `type` for unions, intersections, mapped/conditional types,
  tuples, and function signatures. Match the surrounding file's convention for plain object
  shapes and stay consistent.
- **Respect `noUncheckedIndexedAccess`:** indexing `arr[i]` or `record[key]` returns
  `T | undefined`. Handle the missing case explicitly instead of appending `!`.
- **Keep generics earned:** introduce a type parameter `<T>` only when it relates at least
  two positions (input to output, or two inputs). A type parameter used once is equivalent
  to its constraint (`unknown` or the base type).

See [`references/type-system-and-modeling.md`](references/type-system-and-modeling.md) for
variance, `exactOptionalPropertyTypes`, branded constructors, and wire validation patterns.

## 5. Functions, modules, and API design

### Naming and signatures

| Item | Case | Notes |
|---|---|---|
| Types, interfaces, classes, React components | `PascalCase` | Acronyms stay consistent per repo (`HttpClient` or `HTTPClient`) |
| Functions, methods, variables, hooks | `camelCase` | Hooks start with `use`; predicates with `is`/`has`/`can`/`should` |
| True module constants | `SCREAMING_SNAKE_CASE` | Config limits, query key prefixes, regexes |
| File names | Match repo | `kebab-case.ts` for modules, `PascalCase.tsx` for React components |

- **Options objects over positional booleans.** `connect(url, true, false)` is unreadable
  and fragile; use `connect(url, { retry: true, credentials: false })`. Group more than
  3–4 related parameters into a typed options object.
- **Explicit return types on exported functions and hooks.** Inferred return types on
  public exports leak accidental changes, slow down `tsc` across project references, and
  fail isolated declarations. Keep local helpers inferred unless a return annotation
  prevents accidental widening.
- **Prefer named exports over `export default`.** Named exports enable reliable renames,
  consistent import names, and clean grepability. Use `export default` only where a
  framework file convention requires it (route modules, Vite/ESLint configs).
- **Avoid bloated barrel files (`index.ts`).** Re-exporting dozens of unrelated modules
  through a root `index.ts` creates circular imports, defeats tree-shaking, and slows
  Vitest/Vite startup. Import directly from feature modules (via path aliases like `@/...`)
  and keep `index.ts` strictly for a package's public entry point.
- **Prefer pure functions and small modules over classes.** Reach for a class only when
  encapsulating long-lived stateful resources (sockets, pools, custom `Error` subclasses)
  or implementing a framework/DOM interface.

### Refactoring someone else's code

- Fix real smells in scope: `any` leaks, unvalidated `as T` casts, floating promises,
  mutating `.sort()` on props/cache data, stale wire types, `||` masking `0`/`""`/`false`,
  and missing cleanup on timers/listeners.
- Preserve observable behavior, public exports, and error semantics unless changing them
  is the task. Flag unclear quirks instead of silently "cleaning" them away.
- Add characterization tests before refactoring untested code.

## 6. Errors and boundary handling

- **Narrow `catch (error: unknown)` explicitly** (`useUnknownInCatchVariables: true`, part
  of `strict`). Never assume `error` is an `Error` instance:

  ```ts
  function errorMessage(error: unknown): string {
    return error instanceof Error ? error.message : String(error)
  }
  ```

- **Preserve cause chains:** wrap low-level failures with
  `throw new ConfigError('Failed to save config', { cause: error })`. Don't discard the
  original error object or swallow failures in an empty `catch {}` block (except narrow
  documented fallbacks like ignoring malformed optional telemetry frames).
- **Use discriminated Result unions for expected domain outcomes** (`{ ok: true; value: T }
  | { ok: false; error: E }`) in parsers, validators, and state transitions where callers
  must handle failure explicitly. Reserve `throw` for programming bugs, violated
  invariants, and unexpected I/O failures.
- **Never ignore `response.ok` on `fetch`.** `fetch` only rejects on network/abort errors,
  not HTTP 4xx/5xx. Check `response.ok` (and parse structured error bodies safely) in one
  shared helper instead of scattering ad-hoc `res.json()` calls.

## 7. Async, streams, and resource lifecycles

- **Pass `AbortSignal` through async I/O.** Wire `AbortController` to `fetch`, timers, and
  streaming readers so unmount, navigation, or timeout cancels work promptly and never
  updates unmounted state.
- **Handle every promise explicitly (`no-floating-promises`).** `await` it, return it, or
  attach `.catch(...)`. Use `void promise` only when the callee already handles its own
  rejections (such as `queryClient.invalidateQueries` or router navigation), never to
  silence an unhandled error.
- **Bound concurrency and clean up resources.** Use `Promise.all` for small independent
  fan-outs, `Promise.allSettled` when partial failure is expected, and a bounded queue/pool
  for large batches. Clear every `setTimeout`, `setInterval`, `EventSource`, `WebSocket`,
  and DOM listener in the matching teardown path.
- **Guard long-lived streams (`EventSource` / WebSocket) cleanly:**
  - Null handlers (`onopen = onmessage = onerror = null`, plus `onclose = null` for
    `WebSocket`) and call `.close()` before opening a replacement connection.
  - Track lifecycle state (`active`, `needsResync`, last cursor/summary) inside the
    effect/subscription closure rather than leaking stale module/ref state across
    remounts.
  - Use exponential backoff with a cap for reconnects, and trigger bounded resyncs on
    reconnect rather than polling storms.

See [`references/async-errors-and-security.md`](references/async-errors-and-security.md)
for `AbortSignal`, SSE/WebSocket reconnects, and security rules.

## 8. React, hooks, and TanStack Query

Consult [`references/react-and-query-patterns.md`](references/react-and-query-patterns.md)
for full examples; keep these core invariants front of mind:

- **Derive state during render; reserve `useEffect` for external systems.** Don't copy
  props or query data into `useState` via `useEffect` unless maintaining an explicit
  editable draft. Synchronize with external subscriptions (SSE, WebSocket, DOM, timers) in
  `useEffect` and always return a complete cleanup function (StrictMode runs setup →
  cleanup → setup in dev).
- **Tie DOM-mounting effects to a callback ref, not `useRef`.** When a `useEffect` mounts
  third-party or plugin UI into a DOM node that can unmount and remount across loading or
  error branches, `useRef` changes silently without re-running the effect — leaving a
  blank element after recovery. Use `const [hostEl, setHostEl] = useState<HTMLElement |
  null>(null)` with `<section ref={setHostEl} />` and include `hostEl` in the effect's
  dependencies so unmount cleans up and remount restores cleanly.
- **Use `useSyncExternalStore` for shared module-level stores/streams** (such as a single
  ref-counted SSE connection shared by multiple components) instead of duplicating
  connections in per-component `useEffect`s.
- **TanStack Query v5 recovery nuances:**
  - Centralize query keys in a typed key factory (`query-keys.ts`) so invalidations match
    active queries reliably.
  - `queryClient.invalidateQueries` reuses an already in-flight initial (`status: 'pending'`)
    request instead of starting a fresh one. When recovering on reconnect while a request
    against a dying server may still be hanging, call `cancelQueries` first (when
    `isFetching > 0`) and then `invalidateQueries` so a `retry: false` query recovers
    instead of landing on an error screen.
  - Guard background reconnect invalidations from reopening interactive prompts the user
    explicitly cancelled (such as credential or approval dialogs), while keeping explicit
    "Retry" buttons working.
- **Protect dirty editor drafts against background resyncs.** When background invalidation
  refreshes server state while the user has unsaved edits, preserve the draft, record the
  server baseline identifier (both revision and content hash when hand-edits can keep a
  revision unchanged), block Save with a clear message if the baseline diverged, and let
  Revert adopt the fresh server state and clear stale errors.

## 9. Everyday idioms and security hygiene

- **Equality and nullish coalescing:** always use `===` / `!==`. Use `??` (nullish
  coalescing) instead of `||` for defaults whenever `0`, `""`, `NaN`, or `false` are valid
  values.
- **Avoid delimiter collisions in composite keys.** When serializing multi-field cache or
  comparison keys (for example model refs like `org/model:Q4_K_M` containing `:`), use
  `JSON.stringify([...])` with sorted arrays (`[...xs].sort()`) rather than joining with
  `:`, `,`, or `|`.
- **Use `Map` and `Set` for dynamic keys and membership.** Plain objects inherit
  `Object.prototype` keys (`toString`, `constructor`, `__proto__`) and degrade on frequent
  deletions. Use `Object.hasOwn(obj, key)` when inspecting plain records.
- **Security hygiene:**
  - Rely on React's default text escaping or `element.textContent`; avoid
    `dangerouslySetInnerHTML` and `innerHTML` on untrusted data (sanitize with DOMPurify if
    HTML rendering is genuinely required).
  - Validate dynamic URLs with `new URL(input, base)` and explicitly check `protocol`
    (`http:` / `https:`) and `origin` (`url.origin === window.location.origin`) to block
    `javascript:` URLs and cross-origin leaks.
  - In Node/server code: use `child_process.execFile` / `spawn` with an argument array
    (never `exec` or `shell: true` with interpolated strings), parameterized SQL queries,
    `crypto.randomBytes` / `crypto.randomUUID` / `crypto.timingSafeEqual` for tokens and
    secret checks (never `Math.random` or `===`), and path-containment checks after
    `path.resolve` / `fs.realpath`.

## 10. Project layout, `tsconfig.json`, and tooling

- **ESM by default** (`"type": "module"` in `package.json`). Use `import type` with
  `verbatimModuleSyntax: true` so bundlers and native Node type-stripping never emit
  broken value imports.
- **Pin tool and package versions cleanly:** use `pnpm` (or the repo's existing package
  manager) with a committed lockfile and `packageManager` field. In CI and reproducible
  local runs, install with `--frozen-lockfile`.
- **Libraries declare explicit `exports` and `types`** in `package.json` (`types` first in
  each export condition), avoid shipping uncompiled `.ts` unless intended for a monorepo
  workspace, and run `publint` / `attw` (`@arethetypeswrong/cli`) before publishing.
- **Skip redundant build/config drift:** keep `tsconfig.json` bases shared across
  monorepo packages, separate app (`tsconfig.app.json`) and Node/tooling
  (`tsconfig.node.json`) configs via project references (`tsc -b`), and keep `.env` secrets
  out of `VITE_*` / `NEXT_PUBLIC_*` client bundles.

## 11. JSDoc and comments

- Write concise JSDoc (`/** ... */`) on exported functions, types, and non-obvious hooks.
  Don't duplicate TypeScript parameter or return types in `@param {string}` tags — document
  invariants, units, ownership/mutation, side effects, and failure modes.
- Inline comments explain *why* (protocol quirks, race windows, upstream workarounds with
  links), never *what* the next line literally does. Remove commented-out code rather than
  leaving it behind.

## 12. Tests

See [`references/testing-vitest-and-playwright.md`](references/testing-vitest-and-playwright.md)
for patterns and helpers:

- **Test behavior, not implementation details.** Query DOM by accessible roles and labels
  (`getByRole`, `getByLabelText`) rather than CSS classes or internal state. Prefer real
  `QueryClient` instances and thin transport fakes over mocking internal helpers.
- **Make assertions mutation-proof:**
  - Test list-order invariance with at least two distinct elements (`['a', 'b']` vs
    `['b', 'a']`), never a single-element list.
  - Cover every branch and predicate clause individually (use `it.each` for field matrices
    and single-clause inputs) plus negative cases (unchanged telemetry, malformed frames,
    empty peers, cancelled prompts).
  - Verify real async state transitions end-to-end (for example a `useQuery` with
    `retry: false` actually recovering after invalidation, not only spying that
    `invalidateQueries` was called).
- **Flush fake timers cleanly:** when `vi.useFakeTimers()` is active alongside Promises or
  TanStack Query, use `await vi.advanceTimersByTimeAsync(ms)` inside `await act(async () => ...)`
  so both timers and microtasks settle deterministically. Always restore real timers,
  mocks, stubs, and module-level singletons (credentials, shared stores, DOM) in
  `afterEach`.
- **Verify runtime scenarios end-to-end:** when a fix spans a browser + live backend
  (SSE reconnects, proxy headers, process restarts), back unit tests with at least one
  Playwright or live-server check against the real backend.

## 13. Performance, in order

Measure with browser DevTools, React Profiler, or Node `--cpu-prof` before optimizing:

1. **Fix data structures and request churn first:** `Map`/`Set` (`O(1)`) over repeated
   `.find()`/`.includes()` scans (`O(n)`), skip no-op invalidations (e.g., ignore peers
   with no models so client joins don't trigger backend scans), and avoid refetch storms on
   flapping connections.
2. **Avoid unnecessary React work:** keep derived values cheap or memoized when passed to
   heavy subtrees, stabilize callback identities only where memoized children or effect
   dependencies actually need them, and split large route bundles with dynamic `import()`.
3. **Cut allocation and serialization overhead:** avoid deep-cloning large trees on every
   keystroke or telemetry tick, keep hot loops free of repeated regex compilation, and
   avoid barrel-file imports that pull unused dependencies into the client bundle.

## 14. Final checklist

Before returning TypeScript code, confirm:

- The repo's check command (or `tsc --noEmit`/`tsc -b`, `eslint --max-warnings=0`,
  formatter check, and `vitest run`) passes with zero warnings.
- No new `any`, no unverified `as T` across runtime boundaries, and any wire types match
  the real backend serializer.
- Discriminated unions use exhaustive `never` checks; `readonly` protects inputs and cache
  data; `??` is used instead of `||` where `0`/`""`/`false` are valid.
- Every `catch` narrows `unknown`, preserves `{ cause }`, and checks `response.ok` on
  `fetch`; no unhandled floating promises.
- Effects clean up timers, listeners, `AbortController`, and streams; DOM-mounting effects
  use a callback ref when the host element can unmount/remount; TanStack Query reconnect
  recovery handles both idle and in-flight (`cancelQueries` + `invalidateQueries`) queries
  without reopening cancelled user prompts or clobbering dirty drafts.
- Tests are hermetic (`afterEach` resets timers, mocks, globals, and module state), test
  behavior with mutation-resistant assertions, and include regression tests for every bug
  fix.

## References

Read these when you need deeper rules, edge cases, or copy-ready configs:

- [`references/type-system-and-modeling.md`](references/type-system-and-modeling.md): strict
  compiler flags, narrowing, discriminated unions, branded types, variance, `satisfies`,
  and wire-vs-domain validation.
- [`references/async-errors-and-security.md`](references/async-errors-and-security.md):
  `unknown` catch, `Error.cause`, Result types, `AbortSignal`, SSE/WebSocket reconnect
  patterns, and browser/Node security hygiene.
- [`references/react-and-query-patterns.md`](references/react-and-query-patterns.md): React
  effect lifecycles, callback refs for remounting DOM hosts, `useSyncExternalStore`,
  TanStack Query v5 recovery/cancellation, and dirty-draft conflict protection.
- [`references/testing-vitest-and-playwright.md`](references/testing-vitest-and-playwright.md):
  Vitest fake timers, Testing Library queries, mutation-killing test design, hermetic
  state resets, and Playwright E2E checks.
- [`references/tsconfig-linting-and-packaging.md`](references/tsconfig-linting-and-packaging.md):
  copy-ready `tsconfig.json` (app/library/monorepo), two-tier `typescript-eslint` and Biome
  configs, `package.json` `exports`, and `pnpm` hygiene.
