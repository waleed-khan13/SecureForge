const security=require('eslint-plugin-security')
module.exports=[{files:['**/*.{js,cjs,mjs,jsx,ts,tsx,cts,mts}'],languageOptions:{parser:require('@typescript-eslint/parser'),parserOptions:{ecmaFeatures:{jsx:true}}},plugins:{security},rules:{...security.configs.recommended.rules,'no-eval':'error','no-implied-eval':'error'}}]
