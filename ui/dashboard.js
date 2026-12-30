const names={'next-eslint':'Next.js ESLint','react-hooks':'React Hooks','typescript-eslint':'TypeScript ESLint',oxlint:'Oxlint','osv-scanner':'OSV-Scanner','eslint':'ESLint','phpstan':'PHPStan','zap':'ZAP','gitleaks':'Gitleaks','trivy':'Trivy','cppcheck':'Cppcheck','gosec':'gosec','findsecbugs':'FindSecBugs'}
const inputs={'next-eslint':'Next.js project','react-hooks':'React or JSX','typescript-eslint':'TypeScript files',oxlint:'JS or TS source',bandit:'Python (.py)', 'cargo-audit':'Cargo.lock',checkov:'Terraform, Dockerfile or Kubernetes YAML','clang-tidy':'C or C++ source',clippy:'Cargo.toml',cppcheck:'C or C++ source',eslint:'JavaScript or TypeScript',findsecbugs:'compiled Java (.class)',gosec:'go.mod',hadolint:'Dockerfile',phpstan:'PHP (.php)',playwright:'Playwright config or HTML (offline smoke)',roslyn:'.csproj',shellcheck:'shell scripts (.sh or .bash)',spotbugs:'compiled Java (.class)',zap:'HAR test traffic', 'osv-scanner':'supported package manifest'}
function activity(parent,msg){
 const x=msg.input||{},display=names[msg.active]||msg.active
 const root=msg.root||$('path').value
 const file=x.source&&x.source!=='.'?x.source:root
 const total=x.total||0
 const label=(x.phase||'Project scope')+' · '+file
 const card=el(parent,'div','');card.className='current'
 el(card,'b',display+' · '+(total?x.done+' / '+total+' inputs processed':'Running'))
 el(card,'div',label)
 const meter=el(card,'progress','');meter.setAttribute('aria-label',display+' live progress')
 if(total){meter.max=total;meter.value=x.done}
}
function board(parent,tools,finished,msg){
 parent.replaceChildren()
 const count=t=>t.items?.length??t.count??0
 const done=tools.filter(t=>t.status==='Completed')
 const peak=Math.max(1,...done.map(count))
 if(msg?.stack?.length)el(parent,"p","Detected · "+msg.stack.join(" · "))
 const header=el(parent,'div','');header.className='totals'
 function stat(label,value){let col=el(header,'div','');el(col,'b',value);el(col,'div',label)}
 const skips=tools.filter(t=>t.status==='Not applicable').length
 stat(finished?'Applicable checks completed':'Tools completed',done.length+' / '+(finished?tools.length-skips:tools.length))
 stat('Raw findings',done.reduce((n,t)=>n+count(t),0))
 stat('Project score',finished?ratio(tools):'After scan')
 if(msg?.active)activity(parent,msg)
 if(finished)el(parent,'p',tools.length+' tools assessed · '+skips+' not applicable · '+(tools.length-skips-done.length)+' incomplete · '+(tools.length>skips?Math.round(100*done.length/(tools.length-skips))+'% of applicable checks completed':'No applicable checks'))

 el(parent,'p',finished?'Bars show raw finding counts. Only native project points count toward the score.':'Checks run one at a time. Bars show raw finding counts.')
 const box=el(parent,'div','');box.className='tooltable'
 for(const [i,t] of tools.entries()){
  const row=el(box,'div','');row.className='toolrow'+(t.status==='Running'?' active':'')
  el(row,'b',String(i+1).padStart(2,'0')+'  '+(names[t.name]||t.name))
  el(row,'div',t.status)
  const m=el(row,'div',t.status==='Not applicable'?'Needs '+(inputs[t.name]||'matching inputs'):metric(t))
  if(t.status==='Completed'&&t.name==='opengrep')el(m,'div','Local rules only')
  if(t.status==='Running'&&msg)activity(m,msg)
  if(t.status==='Completed'&&count(t)>0){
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
 const prev=$('result').querySelector('.tooltable')?.scrollTop||0
 board($('result'),catalog.map(t=>rows.get(t.name)||{name:t.name,status:t.name===msg?.active?'Running':'Queued'}),false,msg)
 const table=$('result').querySelector('.tooltable')
 const active=table.querySelector('.active')
 if(active&&lastActive!==msg?.active)table.scrollTop=Math.max(0,active.offsetTop-table.clientHeight/2)
 else table.scrollTop=prev
 lastActive=msg?.active
}
let lastActive
