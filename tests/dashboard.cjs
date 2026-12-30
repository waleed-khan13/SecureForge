const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const {ratio,metric}=require('../src/metrics.js')
let tools=Array.from({length:24},(_,i)=>({name:'tool'+i,status:'Completed',items:[],score:i<4?{value:80,max:100}:null}))
tools[4]={name:'eslint',status:'Completed',items:[{lintLevel:2},{lintLevel:1}]}
tools[5]={name:'trivy',status:'Completed',items:[{kind:'Vulnerabilities'},{kind:'Secrets'}]}
tools[6]={name:'skip',status:'Not applicable',items:[],score:{value:0,max:500}}
assert.equal(ratio(tools),'320 / 400 points · 80% · 4 scored')
assert.equal(ratio(tools.slice(4)),'No native project scores')
assert.equal(metric(tools[4]),'1 errors · 1 warnings')
;(async()=>{
 const browser=await chromium.launch({channel:'msedge'})
 try{
 let p=await browser.newPage()
 p.setDefaultTimeout(30000)
 await p.addInitScript(rows=>{
 window.__TAURI__={core:{invoke:async(k,o)=>{
 if(k==='inventory')return rows.map(x=>({...x,state:'Registered',score:null}))
 if(k==='share_report'){window.sel=o.stamp;return o.stamp}
 if(k==='ai_state')return {selected:window.sel||'',draft:window.draft||''}
 if(k==='scan'){await new Promise(r=>setTimeout(r,2200));return {stack:["Next.js","TypeScript"],scans:rows,stamp:'1999999999999999999',grouped:Array.from({length:120},(_,i)=>({id:'example-'+i,file:'src/demo.js',line:i+1,tools:['eslint']}))}}
 if(k==='progress')return {active:rows[1].name,message:'running',input:{phase:'Checking file',source:'src/demo.js',done:3,total:10},completed:[rows[0]]}
 }}}
 },tools)
 await p.goto(require('node:url').pathToFileURL(require('node:path').resolve('ui/index.html')).href)
 assert.equal(await p.locator('.toolrow').count(),24)
 await p.fill('#path','D:/demo');await p.click('#start')
 await p.waitForSelector('.active');assert.equal(await p.locator('.active').count(),1)
 assert.equal(await p.locator('.active progress').getAttribute('value'),'3')
 assert.match(await p.innerText('.active'),/src\/demo.js/)
 await p.waitForSelector('#print')
 assert.match(await p.innerText('body'),/Detected · Next.js · TypeScript/);await p.click('.findings summary')
 await p.waitForSelector('.matches .row')
 assert.equal(await p.locator('.matches .row').count(),10)
 await p.getByText('Next',{exact:true}).click()
 assert.match(await p.innerText('.findings'),/11–20 of 120/)
 await p.fill('.findings input','example-119')
 assert.equal(await p.locator('.matches .row').count(),1)
 assert.equal(await p.locator('.toolrow').count(),24)
 assert((await p.innerText('.totals')).includes('320 / 400 points'))
 await p.click('.private summary');await p.getByText('Share for AI review',{exact:true}).click()
 await p.getByText(/Access enabled\./).waitFor()
 await p.evaluate(()=>window.draft='Draft QA')
 await p.getByText(/Draft QA/).waitFor()
 await p.getByText('Stop sharing',{exact:true}).click()
 await p.getByText(/Access off\./).waitFor()
 console.log('PASS 24 rows, progress, score exclusion, access, automatic draft and revocation')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)})
