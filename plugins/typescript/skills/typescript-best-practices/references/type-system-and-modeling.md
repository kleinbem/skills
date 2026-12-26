# Type system and data modeling

Condensed reference for strict TypeScript typing, narrowing, generics, and boundary
modeling.

## 1. Compiler flags that catch real bugs

- `strict: true` enables `strictNullChecks`, `noImplicitAny`, `strictFunctionTypes`,
  `strictBindCallApply`, `strictPropertyInitialization`, `noImplicitThis`,
  `useUnknownInCatchVariables`, and `alwaysStrict`.
- `noUncheckedIndexedAccess: true` types `arr[i]` and `record[k]` as `T | undefined`,
  catching out-of-bounds and missing-key assumptions at compile time.
- `exactOptionalPropertyTypes: true` distinguishes `{ a?: string }` (property may be
  omitted) from `{ a?: string | undefined }` (property may be explicitly `undefined`).
  Turn it on in libraries and core state modules where `Object.keys` or spread semantics
  matter.
- `verbatimModuleSyntax: true` enforces `import type` / `export type` for type-only
  symbols so bundlers and Node type-stripping never emit broken runtime imports.
- `erasableSyntaxOnly: true` (TS 5.8+) rejects TS-only runtime emit constructs (`enum`,
  `namespace` with runtime code, constructor parameter properties `constructor(public x)`)
  so code runs directly under native TypeScript stripping.

## 2. `as const` objects over `enum`

TypeScript `enum` emits runtime IIFE objects, has reverse-mapping quirks for numeric
enums, and fails `erasableSyntaxOnly`. Use a frozen `as const` object plus a derived union:

```ts
export const NodeState = {
  Client: 'client',
  Standby: 'standby',
  Loading: 'loading',
  Serving: 'serving'
} as const

export type NodeState = (typeof NodeState)[keyof typeof NodeState]
```

## 3. `satisfies` vs type annotation vs `as`

- `const cfg: Config = { ... }` validates the value **and widens** the inferred type to
  `Config`, losing literal keys and specific property types.
- `const cfg = { ... } as Config` **silences** missing/mismatched fields (unsound).
- `const cfg = { ... } satisfies Config` validates conformance **while preserving** exact
  inferred literal types.

```ts
const ROUTES = {
  home: '/',
  config: '/configuration'
} as const satisfies Record<string, `/${string}`>
// ROUTES.config keeps literal type '/configuration'
```

## 4. Narrowing and runtime boundary validation

TypeScript types disappear at runtime. At every untrusted boundary (`fetch`, `EventSource`,
`JSON.parse`, `localStorage`, `postMessage`, CLI/env input):

1. Check the actual backend serializer (e.g., Rust `serde`, Python Pydantic, Go `json`
   tags) so declared wire types match reality instead of stale assumptions.
2. Parse into domain types once at the edge using a schema library (`valibot`, `zod`) or a
   narrow type guard (`isRecord`, `typeof`, `Array.isArray`).

```ts
function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

export function parseConfigHash(raw: unknown): string | null {
  if (!isRecord(raw) || typeof raw.config_hash !== 'string') return null
  return raw.config_hash.length > 0 ? raw.config_hash : null
}
```

## 5. Discriminated unions and exhaustiveness

Prefer a tagged union over an object with multiple optional fields that are only valid in
certain states:

```ts
export type FetchResult<T> =
  | { readonly status: 'ok'; readonly data: T }
  | { readonly status: 'http_error'; readonly code: number; readonly message: string }
  | { readonly status: 'network_error'; readonly cause: unknown }

function assertNever(value: never): never {
  throw new Error(`Unhandled case: ${String(value)}`)
}

export function summarize<T>(result: FetchResult<T>): string {
  switch (result.status) {
    case 'ok':
      return 'ok'
    case 'http_error':
      return `HTTP ${result.code}: ${result.message}`
    case 'network_error':
      return 'network error'
    default:
      return assertNever(result)
  }
}
```

## 6. Branded types and variance

- **Branded primitives** stop swapped IDs or units with zero runtime cost:

  ```ts
  declare const nodeIdBrand: unique symbol
  export type NodeId = string & { readonly [nodeIdBrand]: 'NodeId' }

  export function parseNodeId(raw: string): NodeId {
    const trimmed = raw.trim()
    if (!trimmed) throw new Error('NodeId must be non-empty')
    return trimmed as NodeId
  }
  ```

- **Read-only covariance:** `T[]` is mutable (effectively invariant in safe code), whereas
  `readonly T[]` lets a function accepting `readonly Animal[]` safely take `Dog[]` without
  risking accidental mutation.
- **Explicit variance annotations (`in` / `out`, TS 4.7+):** helpful on complex library
  generic interfaces (`interface Reader<out T>`, `interface Sink<in T>`) to speed up
  structural checking and catch accidental variance flips.
