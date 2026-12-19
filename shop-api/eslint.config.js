// eslint.config.js: 02-06에서 eslint-plugin-security를 돌리는 설정입니다.
// 이 플러그인의 규칙은 모두 warn입니다. CI에서 막으려면 --max-warnings 0을 줍니다(make scan-eslint).
// TODO(P2 확인): eslint-plugin-security 4.2.1의 flat config 이름(configs.recommended)을 설치 뒤 확인합니다.
const pluginSecurity = require('eslint-plugin-security');

module.exports = [
  {
    ignores: ['node_modules/**', 'data/**', 'coverage/**'],
  },
  pluginSecurity.configs.recommended,
  {
    files: ['**/*.js'],
    languageOptions: {
      ecmaVersion: 2024,
      sourceType: 'commonjs',
      globals: {
        require: 'readonly',
        module: 'writable',
        process: 'readonly',
        __dirname: 'readonly',
        console: 'readonly',
        Buffer: 'readonly',
        fetch: 'readonly',
        Response: 'readonly',
        AbortSignal: 'readonly',
        URL: 'readonly',
        globalThis: 'readonly',
      },
    },
  },
];
