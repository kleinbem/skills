# `tsconfig.json`, linting, and packaging

Copy-ready configurations for modern TypeScript apps and libraries.

## 1. `tsconfig.json` templates

### Application (Vite / bundler + React)

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2023", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "moduleResolution": "bundler",
    "jsx": "react-jsx",
    "noEmit": true,
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "noImplicitOverride": true,
    "noFallthroughCasesInSwitch": true,
    "verbatimModuleSyntax": true,
    "isolatedModules": true,
    "erasableSyntaxOnly": true,
    "skipLibCheck": true
  },
  "include": ["src"]
}
```

### Library (Node ESM / published package)

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2023"],
    "module": "NodeNext",
    "moduleResolution": "NodeNext",
    "outDir": "dist",
    "rootDir": "src",
    "declaration": true,
    "declarationMap": true,
    "sourceMap": true,
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "noPropertyAccessFromIndexSignature": true,
    "noImplicitOverride": true,
    "noFallthroughCasesInSwitch": true,
    "verbatimModuleSyntax": true,
    "isolatedModules": true,
    "erasableSyntaxOnly": true,
    "skipLibCheck": true
  },
  "include": ["src"]
}
```

## 2. Two-tier ESLint flat config (`eslint.config.js`)

Pair `typescript-eslint` type-checked presets with `eslint-config-prettier` so ESLint owns
correctness and Prettier owns formatting:

```js
import js from '@eslint/js'
import tseslint from 'typescript-eslint'
import prettier from 'eslint-config-prettier'

export default tseslint.config(
  js.configs.recommended,
  // Baseline: recommendedTypeChecked; strict libraries: strictTypeChecked
  ...tseslint.configs.recommendedTypeChecked,
  {
    languageOptions: {
      parserOptions: {
        projectService: true,
        tsconfigRootDir: import.meta.dirname
      }
    },
    rules: {
      '@typescript-eslint/consistent-type-imports': ['error', { prefer: 'type-imports' }],
      '@typescript-eslint/no-floating-promises': 'error',
      '@typescript-eslint/no-misused-promises': 'error',
      '@typescript-eslint/switch-exhaustiveness-check': 'error',
      '@typescript-eslint/no-explicit-any': 'error'
    }
  },
  prettier
)
```

For React projects, add `eslint-plugin-react-hooks` (`recommended` rules for hooks and
exhaustive-deps). Always run CI with `--max-warnings=0`.

### Biome alternative

When a project uses Biome instead of ESLint + Prettier, enable `recommended: true` plus
`suspicious.noExplicitAny: "error"`, `style.useImportType: "error"`, and
`correctness.useExhaustiveDependencies: "error"` in `biome.json`, and run `biome check .`
in CI.

## 3. `package.json` for ESM libraries

Put `"types"` **first** in every conditional export entry, specify `"sideEffects": false`
for tree-shaking when pure, and expose explicit entry points:

```json
{
  "name": "@scope/pkg",
  "version": "0.1.0",
  "type": "module",
  "sideEffects": false,
  "exports": {
    ".": {
      "types": "./dist/index.d.ts",
      "import": "./dist/index.js"
    }
  },
  "files": ["dist"],
  "engines": { "node": ">=22" },
  "scripts": {
    "build": "tsc -b",
    "typecheck": "tsc -b --pretty false",
    "lint": "eslint . --max-warnings=0 && prettier . --check",
    "test": "vitest run",
    "validate": "pnpm run lint && pnpm run typecheck && pnpm test && pnpm run build"
  }
}
```

Validate published package metadata and ESM/CJS typings with `publint` and
`@arethetypeswrong/cli` (`attw --pack`).
