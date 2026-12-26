import js from '@eslint/js'
import vue from 'eslint-plugin-vue'
import ts from 'typescript-eslint'
export default [
  js.configs.recommended,
  ...ts.configs.recommended,
  ...vue.configs['flat/essential'],
  {
    files: ['**/*.vue'],
    languageOptions: {
      globals: {
        Event: 'readonly',
        HTMLInputElement: 'readonly',
        HTMLDialogElement: 'readonly',
        HTMLSelectElement: 'readonly',
        File: 'readonly',
        FormData: 'readonly',
        document: 'readonly',
        window: 'readonly',
        URLSearchParams: 'readonly',
        crypto: 'readonly',
        sessionStorage: 'readonly',
      },
      parserOptions: { parser: ts.parser },
    },
    rules: { 'vue/multi-word-component-names': 'off' },
  },
]
