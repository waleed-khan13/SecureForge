const names={'osv-scanner':'OSV-Scanner','eslint':'ESLint','phpstan':'PHPStan','zap':'ZAP','gitleaks':'Gitleaks','trivy':'Trivy','cppcheck':'Cppcheck','gosec':'gosec','findsecbugs':'FindSecBugs'}
function board(parent,tools,finished){
 parent.replaceChildren()
 const count=t=>t.items?.length??t.count??0
 const done=tools.filter(t=>t.status==='Completed')
 const peak=Math.max(1,...done.map(count))
 const header=el(parent,'div','');header.className='totals'
 function stat(label,value){let col=el(header,'div','');el(col,'b',value);el(col,'div',label)}
 stat('Tools completed',done.length+' / '+tools.length)
 stat('Raw findings',done.reduce((n,t)=>n+count(t),0))
 stat('Project score',finished?ratio(tools):'After scan')
 const bar=el(parent,'progress','');bar.max=Math.max(1,tools.length);bar.value=done.length;bar.setAttribute('aria-label','Completed tools')
 el(parent,'p',finished?'Bars show raw finding counts. Only native project points count toward the score.':'Checks run one at a time. Bars show raw finding counts.')
 for(const [i,t] of tools.entries()){
  const row=el(parent,'div','');row.className='toolrow'+(t.status==='Running'?' active':'')
  el(row,'b',String(i+1).padStart(2,'0')+'  '+(names[t.name]||t.name))
  el(row,'div',t.status)
  const m=el(row,'div',metric(t))
  if(t.status==='Completed'){
   const graph=el(m,'progress','');graph.max=peak;graph.value=count(t);graph.setAttribute('aria-label',t.name+' raw findings')
  }
 }
}
let catalog=[]
async function loadBoard(){
 try{catalog=await invoke('inventory');if(!$('result').children.length)board($('result'),catalog.map(t=>({...t,status:t.state==='Registered'?'Ready':t.state})),false)}
 catch(e){$('status').textContent='Tool list unavailable. '+String(e)}
}
function live(msg){
 const rows=new Map((msg?.completed||[]).map(x=>[x.name,x]))
 board($('result'),catalog.map(t=>rows.get(t.name)||{name:t.name,status:t.name===msg?.active?'Running':'Queued'}),false)
}
