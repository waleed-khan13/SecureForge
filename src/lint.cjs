// Use the packaged security policy. Never load project configuration or inline policy changes.
const path=require('node:path')
const {ESLint}=require('../tools/eslint/node_modules/eslint')
const [offset,total,...files]=process.argv.slice(2)
const lint=new ESLint({overrideConfigFile:path.resolve(__dirname,'../tools/eslint/secure.cjs'),ignore:false,allowInlineConfig:false})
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
