function nativeScore(t){
 const s=t.score
 return t.status==='Completed'&&s&&Number.isFinite(s.value)&&Number.isFinite(s.max)&&s.max>0&&s.value>=0&&s.value<=s.max?s:null
}
function ratio(tools){
 const scores=tools.map(nativeScore).filter(Boolean)
 if(!scores.length)return 'No native project scores'
 const total=scores.reduce((n,s)=>n+s.value,0),max=scores.reduce((n,s)=>n+s.max,0)
 const fmt=x=>Number(x.toFixed(2))
 return fmt(total)+' / '+fmt(max)+' points · '+fmt(total/max*100)+'% · '+scores.length+' scored'
}
function metric(t){
 if(t.status!=='Completed')return '—'
 const count=t.items?.length??t.count??0,s=nativeScore(t)
 if(s)return s.value+' / '+s.max+' points · '+count+' findings'
 if(t.name==='eslint'&&t.items?.every(x=>[1,2].includes(x.lintLevel))){
  const errors=t.items.filter(x=>x.lintLevel===2).length
  return errors+' errors · '+(count-errors)+' warnings'
 }
 if(t.name==='trivy'&&t.items?.every(x=>x.kind)){
  const secrets=t.items.filter(x=>x.kind==='Secrets').length
  return (count-secrets)+' vulnerabilities · '+secrets+' secrets'
 }
 const unit={'eslint':'lint messages','osv-scanner':'vulnerabilities','cargo-audit':'advisories','gitleaks':'secret alerts','playwright':'test findings','checkov':'policy findings'}[t.name]||'findings'
 return count+' '+unit
}
if(typeof module!=='undefined')module.exports={metric,ratio}
