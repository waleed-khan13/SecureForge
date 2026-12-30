// Use the packaged security policy. Never load project configuration or inline policy changes.
const path=require('node:path')
const [mode,offset,total,...files]=process.argv.slice(2)
const load=require('module').createRequire(path.resolve(__dirname,'../runtime/web/package.json'))
function create(){
if(mode!=='eslint'){
 const {ESLint}=load('eslint')
 const [key,pkg,rules]={
 'typescript-eslint':['@typescript-eslint','@typescript-eslint/eslint-plugin',{'no-explicit-any':'warn','no-non-null-assertion':'warn','no-unsafe-declaration-merging':'error','no-misused-new':'error','no-duplicate-enum-values':'error'}],
 'next-eslint':['@next/next','@next/eslint-plugin-next',{'no-sync-scripts':'error','no-html-link-for-pages':'off','no-img-element':'warn','no-head-element':'warn','no-async-client-component':'error','no-before-interactive-script-outside-document':'warn'}],
 'react-hooks':['react-hooks','eslint-plugin-react-hooks',{'rules-of-hooks':'error','exhaustive-deps':'warn'}]
 }[mode]
 return new ESLint({overrideConfigFile:true,ignore:false,allowInlineConfig:false,overrideConfig:[{files:['**/*.{js,mjs,cjs,jsx,ts,tsx,cts,mts}'],languageOptions:{parser:load('@typescript-eslint/parser'),parserOptions:{ecmaFeatures:{jsx:true}}},plugins:{[key]:load(pkg)},rules:Object.fromEntries(Object.entries(rules).map(([id,v])=>[key+'/'+id,v]))}]})
}
const {ESLint}=require('../tools/eslint/node_modules/eslint')
return new ESLint({overrideConfigFile:path.resolve(__dirname,'../tools/eslint/secure.cjs'),ignore:false,allowInlineConfig:false})
}
const lint=create()
;(async()=>{
 const output=[]
 for(const [i,file] of files.entries()){
  process.stderr.write('SF:'+JSON.stringify({source:path.relative(process.cwd(),file),done:+offset+i,total:+total,phase:'Checking file'})+'\n')
  const [result]=await lint.lintFiles([file])
  if(!result) throw Error('No lint result')
  output.push({filePath:result.filePath,messages:result.messages.map(({ruleId,line,column,severity,fatal})=>({ruleId,line,column,severity,fatal}))})
 }
 process.stdout.write(JSON.stringify(output))
})().catch(()=>{process.exitCode=2})
