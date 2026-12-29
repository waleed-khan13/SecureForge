const $=id=>document.getElementById(id),invoke=window.__TAURI__.core.invoke
function show(t){$('archive').hidden=true;$('past').className='';$('project').hidden=t;$('library').hidden=!t;$('home').className=t?'':'on';$('tools').className=t?'on':''}
$('home').onclick=()=>show(false);$('tools').onclick=()=>{show(true);refresh()}
function el(parent,tag,value){let e=document.createElement(tag);e.textContent=value;parent.append(e);return e}
async function refresh(){if($('library').hidden)return;let items=await invoke('inventory');$('list').replaceChildren();for(let x of items){let r=el($('list'),'div',x.name);r.className='row';el(r,'span',x.state)}}
setInterval(refresh,2500)
let remote=false
function mode(v){remote=v;$('trusted').checked=false;$('localonly').hidden=v;$('local').className=v?'':'on';$('remote').className=v?'on':'';$('browse').hidden=v;$('path').value='';$('path').placeholder=v?'https://github.com/owner/repository':'Select a project folder'}
$('remote').onclick=()=>mode(true);$('local').onclick=()=>mode(false)
$('browse').onclick=async()=>{let p=await invoke('pick');if(p){$('trusted').checked=false;$('path').value=p}}
$('path').oninput=()=>{$('trusted').checked=false}
$('start').onclick=async()=>{
let path=$('path').value.trim(),s=$('status'),r=$('result')
if(!path||remote!==path.startsWith('https://github.com/')){s.textContent='Choose a valid project first.';return}
r.replaceChildren();live();s.textContent='Working through local checks…';let controls=document.querySelectorAll('#setup button,input');controls.forEach(b=>b.disabled=true)
let polling=true;let tick=setInterval(async()=>{try{const msg=await invoke('progress');if(polling&&msg?.message){s.textContent=msg.message;live(msg)}}catch{}},800)
try{let data=await invoke('scan',{path,trusted:!remote&&$('trusted').checked});render(data,path)}
catch(e){r.replaceChildren();s.textContent=String(e)}finally{polling=false;clearInterval(tick);$('trusted').checked=false;controls.forEach(b=>b.disabled=false)}}
$('brand').value=localStorage.brand||''
$('brand').oninput=()=>{localStorage.brand=$('brand').value}
$('past').onclick=async()=>{show(false);$('home').className='';$('project').hidden=true;$('archive').hidden=false;$('past').className='on';let list=$('pastlist');list.replaceChildren()
for(let x of await invoke('history')){if(!x.data?.scans)continue;let b=el(list,'button',new Date(Number(x.time)/1e6).toLocaleString('en-US')+' · '+x.data.repository);b.onclick=()=>{show(false);render({...x.data,stamp:x.time},x.data.repository)}}
if(!list.children.length)list.textContent='Your first report will appear here.'}
function render(data,path){let r=$('result'),s=$('status');r.replaceChildren();let a=el(r,'article',''),seen=new Map()
el(a,'small',localStorage.brand||'SECUREFORGE');if(data.stamp&&data.grouped)reviewPanel(a,data.stamp)
if(data.grouped){for(const i of data.grouped)seen.set(JSON.stringify(i),new Set(i.tools))}else for(let x of data.scans)for(let i of x.items){let k=JSON.stringify({...i,file:i.file.replaceAll('"','').replaceAll('\\\\','/').toLowerCase()});if(!seen.has(k))seen.set(k,new Set());seen.get(k).add(x.name)}
let raw=data.scans.reduce((n,x)=>n+x.items.length,0);el(a,'h2',seen.size+' unique findings');el(a,'p',raw+' raw findings · '+(raw-seen.size)+' duplicates grouped');el(a,'p',path)
let relevant=data.scans.filter(x=>x.status!=='Not applicable'),done=relevant.filter(x=>x.status==='Completed').length
s.textContent='Local report • '+(data.trusted?'Trusted project checks':'Static review')
el(a,'p',done+' of '+relevant.length+' applicable checks completed · '+(data.scans.length-relevant.length)+' not applicable')
el(a,'p',(done&&done===relevant.length?'Checks finished':'Incomplete coverage')+' · Reconnaissance not tested')
board(el(a,'div',''),data.scans,true)
el(a,'h3','Grouped findings')
for(let [k,n] of seen){let i=JSON.parse(k);el(a,'p',i.id+(i.identifiers?.some(x=>x!==i.id)?' ('+i.identifiers.filter(x=>x!==i.id).join(', ')+')':'')+' · '+i.file+' '+(i.line||'')+' — '+[...n].join(', '))}
if(data.stamp){let save=el(a,'button','Save branded PDF');save.className='on';save.onclick=async()=>{save.disabled=true;try{let dest=await invoke('export_pdf',{stamp:data.stamp,brand:localStorage.brand||'SecureForge'});s.textContent='Saved '+dest;save.textContent='PDF saved in Reports'}catch(e){s.textContent=String(e);save.textContent='Export failed · try Print'}finally{save.disabled=false}}}
let b=el(a,'button','Print');b.id='print';b.onclick=()=>window.print()
r.scrollIntoView({behavior:'smooth'})}

function reviewPanel(parent,stamp){
 const box=el(parent,'details','');box.className='private'
 const title=el(box,'summary','AI review')
 const info=el(box,'p',''),btn=el(box,'button','Share for AI review'),read=el(box,'button','Refresh draft'),draft=el(box,'p','')
 info.setAttribute('role','status');draft.style.whiteSpace='pre-wrap'
 let timer,busy=false,known=false,on=false
 async function update(change=false){
  if(busy)return
  busy=true;clearTimeout(timer);btn.disabled=read.disabled=true
  let timeout
  try{
   const state=await Promise.race([(async()=>{
    if(change)await invoke('share_report',{stamp:on?'':stamp})
    return invoke('ai_state',{stamp})
   })(),new Promise((_,reject)=>{timeout=setTimeout(()=>reject(Error('No response. Refresh to verify access.')),8000)})])
   if(!state)throw Error('Report state unavailable.')
   on=state.selected===stamp;known=true
   title.textContent='AI review · '+(state.draft?'Draft ready':on?'Access enabled':'Off')
   info.textContent=on?'Access enabled. Only rule IDs and tool names are available. '+(state.draft?'The draft is saved locally.':'No review starts automatically. In your connected AI client, ask it to read SecureForge shared findings and save a review draft. Approve the request there. This panel refreshes automatically.'):'Access off. Enabling access replaces the previous report. AI providers can read rule IDs and tool names. Source code and file paths stay local.'
   btn.textContent=on?'Stop sharing':'Share for AI review'
   draft.textContent=state.draft?'Private AI draft · verify before use\n'+state.draft:'No draft saved.'
   if(on&&!state.draft&&box.open)timer=setTimeout(()=>{if(box.isConnected&&box.open)update()},3000)
  }catch(e){known=false;title.textContent='AI review · Check access';info.textContent=String(e)}
  finally{clearTimeout(timeout);busy=false;btn.disabled=!known;read.disabled=false}
 }
 btn.onclick=()=>update(true);read.onclick=()=>update()
 box.ontoggle=()=>{if(box.open)update();else clearTimeout(timer)}
 update()
}
loadBoard()
