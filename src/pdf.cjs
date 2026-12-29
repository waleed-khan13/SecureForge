const fs=require('node:fs'),path=require('node:path')
const {chromium}=require('../tools/playwright/node_modules/playwright')
const root=path.resolve(__dirname,'..','reports')
const escape=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const id=process.argv[2]
if(!/^[0-9]{15,22}$/.test(id))process.exit(2)
const report=JSON.parse(fs.readFileSync(path.join(root,id+'.json'),'utf8'))
const brand=escape((process.argv[3]||'SecureForge').slice(0,70))
const {ratio,metric}=require('./metrics.js')
const tools=report.scans,raw=tools.reduce((n,t)=>n+t.items.length,0)
const applicable=tools.filter(t=>t.status!=='Not applicable'),done=applicable.filter(t=>t.status==='Completed').length
const groups=report.grouped||tools.flatMap(t=>t.items.map(i=>({...i,tools:[t.name]})))
const body=groups.map(i=>'<tr><td><b>'+escape(i.id)+'</b><br>'+escape(i.tools.join(', '))+'</td><td>'+escape(i.file)+(i.line?' · line '+escape(i.line):'')+'</td></tr>').join('')
const datestr=new Date(Number(id)/1e6).toLocaleDateString('en-GB',{dateStyle:'long'})
const html=`<!doctype html><meta charset="utf-8"><style>
*{box-sizing:border-box}body{margin:0;color:#17303a;font:10pt/1.35 "Segoe UI";overflow-wrap:anywhere}
header{border-bottom:3px solid #14786b;padding-bottom:14px;font-size:15pt;font-weight:700}small{color:#177667;font:bold 8pt "Segoe UI";letter-spacing:1px}
h1{font-size:26pt;margin:22px 0 0}h2{font-size:15pt;margin-top:23px;break-after:avoid}
aside{display:flex;gap:14px;margin:22px 0}article{flex:1;padding:12px;background:#e9f4f0;border-radius:8px}strong{display:block;font-size:19pt}p{color:#455d65}table{width:100%;border-collapse:collapse;table-layout:fixed}tr{break-inside:avoid}td,th{text-align:left;padding:4px 8px;border-bottom:1px solid #d5e3e5;vertical-align:top}td:first-child{width:43%}th{background:#183b44;color:white;font-size:9pt}</style>
<header>${brand}</header><h1>Security review</h1><small>${datestr} &nbsp; / &nbsp; ${report.trusted?'TRUSTED LOCAL CHECKS':'STATIC REVIEW'}</small>
<p>${escape(report.repository.split(/[\\/]/).filter(Boolean).pop())}</p>
<aside><article><strong>${done} / ${applicable.length}</strong>Applicable checks completed</article><article><strong>${raw}</strong>Raw findings</article><article><strong>${groups.length}</strong>${report.grouped?'Grouped findings':'Recorded findings'}</article></aside>
<b>${done>0&&done===applicable.length?'Applicable checks finished':'Incomplete coverage'}</b>
<p>Review each finding before release. Unavailable checks require follow-up. This report excludes reconnaissance and does not certify security.</p>
<h2>Findings</h2>${body?'<table><thead><tr><th>Rule and sources</th><th>Location</th></tr></thead>'+body+'</table>':'<p>No findings were recorded by completed checks.</p>'}
<h2>Tool results</h2><p>Project score · ${escape(ratio(tools))}</p><table><thead><tr><th>Tool</th><th>Status</th><th>Result</th></tr></thead>${tools.map(t=>'<tr><td>'+escape(t.name)+'</td><td>'+escape(t.status)+'</td><td>'+escape(metric(t))+'</td></tr>').join('')}</table>`
;(async()=>{let browser=await chromium.launch(fs.existsSync(path.resolve(__dirname,'../runtime/browser/chrome-headless-shell.exe'))?{executablePath:path.resolve(__dirname,'../runtime/browser/chrome-headless-shell.exe'),headless:true}:{channel:'msedge',headless:true})
try{let page=await browser.newPage({javaScriptEnabled:false,offline:true});await page.setContent(html)
let dest=path.join(root,id+'-'+Date.now()+'.pdf')
await page.pdf({path:dest,format:'A4',printBackground:true,displayHeaderFooter:true,headerTemplate:'<span></span>',footerTemplate:'<div style="width:100%;padding:0 15mm;font:9px Arial;color:#456">CONFIDENTIAL &nbsp; · &nbsp; SecureForge <span style="float:right"><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>',margin:{left:'16mm',right:'16mm',top:'15mm',bottom:'19mm'}})
console.log(dest)}finally{await browser.close()}})().catch(()=>process.exit(1))

