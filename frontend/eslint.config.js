import js from '@eslint/js'
import globals from 'globals'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import tseslint from 'typescript-eslint'
import { defineConfig, globalIgnores } from 'eslint/config'

export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      js.configs.recommended,
      tseslint.configs.recommended,
      reactHooks.configs.flat.recommended,
      reactRefresh.configs.vite,
    ],
    languageOptions: {
      globals: globals.browser,
    },
    rules: {
      // Introduced in react-hooks v7 but is overly strict for fetch-on-mount
      // patterns that are idiomatic in this codebase.
      'react-hooks/set-state-in-effect': 'off',
      // Introduced in react-hooks v7; React Compiler handles memoization.
      'react-hooks/preserve-manual-memoization': 'off',
      // Allow exporting variant helpers alongside components (shadcn pattern).
      'react-refresh/only-export-components': [
        'error',
        { allowConstantExport: true, allowExportNames: ['badgeVariants', 'buttonVariants', 'mergeCalendarBlocks', 'META_EVENT_LABELS', 'MetaConfig'] },
      ],
      // Allow unused function parameters prefixed with _ (e.g. noop helpers in tests).
      '@typescript-eslint/no-unused-vars': ['error', { argsIgnorePattern: '^_', varsIgnorePattern: '^_' }],
    },
  },
  {
    // Context/hook modules export non-component symbols by design.
    files: ['src/lib/**/*.{ts,tsx}'],
    rules: {
      'react-refresh/only-export-components': 'off',
    },
  },
])
