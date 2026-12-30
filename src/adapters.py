"""Local adapters. Executed with isolated Python and no project imports."""
import os,time,sys,json,subprocess as sp,pathlib,re,hashlib,xml.etree.ElementTree as ET
P=pathlib.Path
root=P(__file__).resolve().parents[1]
tools=root/'tools'
runtime=root/'runtime'
portable=runtime.is_dir()
node=runtime/'node/node.exe' if portable else P(r'C:\Program Files\nodejs\node.exe')
if portable:
 os.environ['PATH']=os.pathsep.join(str(runtime/f) for f in ('node','jdk/bin','dotnet','rust/bin','git/cmd'))+os.pathsep+os.environ['PATH']
 os.environ.update(JAVA_HOME=str(runtime/'jdk'),DOTNET_ROOT=str(runtime/'dotnet'),DOTNET_NOLOGO='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',DOTNET_MULTILEVEL_LOOKUP='0',CARGO_HOME=str(root/'work/cargo'),DOTNET_CLI_HOME=str(root/'work/dotnet'),RUSTC=str(runtime/'rust/bin/rustc.exe'),SF_BROWSER=str(runtime/'browser/chrome-headless-shell.exe'))

spec={
 'bandit':('*.py','Scripts/bandit.exe'),
 'eslint':('*.js *.cjs *.mjs *.ts *.tsx *.jsx','node_modules/eslint/bin/eslint.js'),
 'shellcheck':('*.sh *.bash','shellcheck.exe'),
 'hadolint':('Dockerfile Dockerfile.* *.dockerfile','hadolint.exe'),
 'checkov':('*.tf *.tf.json','Scripts/checkov'),
 'clang-tidy':('*.c *.cpp *.cc *.cxx','clang-tidy.exe'),
 'cppcheck':('*.cpp *.cc *.c *.cxx','cppcheck.exe'),
 'spotbugs':('*.class','spotbugs.jar'),
 'findsecbugs':('*.class','findsecbugs-plugin*.jar'),
 'phpstan':('*.php','phpstan.phar'),
 'clippy':('Cargo.toml','cargo-clippy.exe'),
 'roslyn':('*.csproj','Microsoft.CodeAnalysis.NetAnalyzers.dll'),
 'cargo-audit':('Cargo.lock','cargo-audit.exe'),
 'gosec':('go.mod','gosec.exe'),
 'playwright':('playwright.config.*','node_modules/playwright/cli.js'),
 'zap':('*.har','zap-*.jar')}
def locate(n):
 d=tools/n
 return next((p for p in d.rglob(spec[n][1]) if p.is_file()),None)
if __name__=='__main__' and sys.argv[1]=='catalog':
 print(json.dumps({n:str(locate(n) or '') for n in spec}));sys.exit()
n=sys.argv[1]; repo=P(sys.argv[2]);trusted=sys.argv[3]=='trusted';exe=P(sys.argv[4])
out=[]
def stop(s):
 print(json.dumps({'status':s}));sys.exit()
def run(args,ok=(0,),cwd=root):
 e=dict(os.environ,GOPROXY='off',GOTOOLCHAIN='local',CHECKOV_SKIP_DOWNLOAD='true',DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONNOUSERSITE='1')
 if portable and str(args[0]) in ('java','dotnet','cargo'):
  args[0]=runtime/{'java':'jdk/bin/java.exe','dotnet':'dotnet/dotnet.exe','cargo':'rust/bin/cargo.exe'}[args[0]]
 if n=='gosec':e['PATH']=str(tools/'gosec/go/bin')+os.pathsep+e['PATH']
 p=sp.run(list(map(str,args)),cwd=cwd,env=e,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=None if n=="eslint" else sp.PIPE,timeout=300 if n=="checkov" else 180,creationflags=sp.CREATE_NO_WINDOW)
 if p.returncode not in ok:stop('Check failed • exit '+str(p.returncode))
 return p.stdout.decode('utf8','replace'),(p.stderr or b'').decode('utf8','replace')
def js(args,ok=(0,1),cwd=root):return json.loads(run(args,ok,cwd)[0])
def add(rule,f,line=None):
 out.append(dict(id=str(rule),file=str(f),line=int(line or 0)))
def progress(f,done,total,phase):
 print('SF:'+json.dumps(dict(source=os.path.relpath(f,repo),done=done,total=total,phase=phase)),file=sys.stderr,flush=True)
def each(files):
 for i,f in enumerate(files):
  progress(f,i,len(files),'Checking input')
  yield f
def scan():
 files=[];last=0
 for d,dirs,names in os.walk(repo):
  if time.monotonic()-last>.2:
   progress(d,0,0,'Finding inputs');last=time.monotonic()
  if n=='eslint' and '--generated' not in sys.argv[5:]:
   dirs[:]=[x for x in dirs if x.lower() not in ('.next','.nuxt','.output','.svelte-kit','.turbo','.angular','.cache','coverage','dist','build','out')]
  dirs[:]=[x for x in dirs if x not in ('.git','.svn','.venv','node_modules','target','__pycache__') and not (P(d)/x).is_symlink() and not (P(d)/x).is_junction()]
  for x in names:
   f=P(d)/x
   if not f.is_symlink() and any(f.match(m) for m in spec[n][0].split()):files.append(f)
 if not files:stop('Not applicable')
 files.sort();progress(repo,0,0,'Checking project')
 if n in ['roslyn','clippy','playwright','phpstan','gosec','clang-tidy','spotbugs','findsecbugs','checkov'] and not trusted:stop('Trusted local project required')
 if n=='zap' and not trusted:stop('Trusted local project required')
 if not exe.is_file():stop('Missing tool')
 if n=='zap':
  import tempfile
  for f in each(files):
   with tempfile.TemporaryDirectory(dir=root/'work',ignore_cleanup_errors=True) as tmp:
    d=P(tmp)
    config={"env":{"contexts":[{"name":"Offline","urls":["https://example.invalid"]}],"parameters":{"failOnError":True,"failOnWarning":False}},"jobs":[
      {"type":"import","parameters":{"type":"har","fileName":str(f),"sendRequests":False}},
      {"type":"passiveScan-wait","parameters":{"maxDuration":2}},
      {"type":"report","parameters":{"template":"traditional-json","reportDir":str(d),"reportFile":"local.json","displayReport":False}}]}
    (d/'plan.yaml').write_text(json.dumps(config),encoding='utf8')
    run(['java','-Xmx512m','-jar',exe,'-cmd','-config','connection.proxyChain.enabled=false','-config','oast.callback.localaddr=127.0.0.1','-dir',d/'profile','-silent','-autorun',d/'plan.yaml'],(0,2),exe.parent)
    result=json.loads((d/'local.json').read_text(encoding='utf-8-sig'))
    if not result.get('site'):stop('No captured responses analyzed')
    for site in result['site']:
     for alert in site.get('alerts',[]):add(alert['pluginid'],f)
 elif n=='bandit':
  for i in range(0,len(files),30):
   progress(files[i],i,len(files),'Batch starting at')
   r=js([exe.parent/'python.exe','-I','-m','bandit','-q','-f','json',*files[i:i+30]])
   if r.get('errors'):stop('Partial • parsing errors')
   for x in r['results']:add(x['test_id'],x['filename'],x['line_number'])
 elif n=='eslint':
  for i in range(0,len(files),30):
   data=js([node,root/'src/lint.cjs',i,len(files),*files[i:i+30]],ok=(0,),cwd=repo)
   for r in data:
    for x in r['messages']:
     add(x['ruleId'] or 'ESLint parser',r['filePath'],x.get('line'))
     out[-1]['lintLevel']=x.get('severity')
 elif n=='checkov':
  r=js([exe.parent/'python.exe','-I',exe,'-d',repo,'--framework','terraform','--skip-download','-o','json'])
  summary=r.get('summary',r)
  if summary.get('parsing_errors'):stop('Partial • Terraform parsing errors')
  if summary.get('resource_count')==0:stop('Not applicable')
  if not isinstance(r.get('results'),dict):stop('Unexpected Checkov output')
  for x in r['results']['failed_checks']:add(x['check_id'],x['file_path'],x['file_line_range'][0])
 elif n in ['shellcheck','hadolint']:
  for f in each(files):
   for x in js([exe,'-f','json',f]):add(('SC' if n=='shellcheck' else '')+str(x['code']),f,x['line'])
 elif n=='cppcheck':
  for f in each(files):
   r=ET.fromstring(run([exe,'--xml','--quiet',f])[1])
   for x in r.findall('.//error'):add(x.get('id'),f,x.find('location').get('line') if x.find('location') is not None else 0)
 elif n=='clang-tidy':
  for f in each(files):
   r=run([exe,'--config={}','--checks=clang-analyzer-*,bugprone-*',f,'--'])[0]
   for line,rule in re.findall(r':(\d+):\d+: warning: .*?\[([^\]]+)\]',r):add(rule,f,line)
 elif n=='phpstan':
  php=tools/n/'runtime/php.exe'
  for f in each(files):
   for k,v in js([php,exe,'analyse','--no-progress','--error-format=json','--level=4',f])['files'].items():
    for x in v['messages']:add(x.get('identifier','PHPStan'),k,x['line'])
 elif n in ['spotbugs','findsecbugs']:
  jar=locate('spotbugs')
  extra=['-pluginList',exe] if n=='findsecbugs' else []
  for f in each(files):
   r=ET.fromstring(run(['java','-jar',jar,'-textui',*extra,'-xml',f])[0])
   for x in r.findall('.//BugInstance'):add(x.get('type'),f)
 elif n=='clippy':
  for f in each(files):
   r=run(['cargo','clippy','--offline','--locked','--message-format=json'],cwd=f.parent)[0]
   for row in r.splitlines():
    x=json.loads(row)
    if x.get('reason')=='compiler-message':
     m=x['message'];s=(m['spans'] or [{}])[0];add((m.get('code') or {}).get('code','rustc'),f.parent/s.get('file_name',f.name),s.get('line_start'))
 elif n=='roslyn':
  for f in each(files):
   if portable and not (f.parent/'obj/project.assets.json').exists():run(['dotnet','restore',f,'--source',root/'rules','-p:NuGetAudit=false'],cwd=f.parent)
   text=run(['dotnet','build',f,'--no-restore','-p:EnableNETAnalyzers=true','-p:AnalysisMode=All','-p:RunAnalyzers=true','-p:ImportDirectoryBuildTargets=false'],cwd=f.parent)[0]
   for file,line,rule in re.findall(r'(?m)^(.+?)\((\d+),\d+\): warning (\w+):',text):add(rule,file,line)
 elif n=='cargo-audit':
  for f in each(files):
   r=js([exe,'audit','--no-fetch','--db',root/'work/advisory-db','--json','--file',f])
   for v in r['vulnerabilities']['list']:add(v['advisory']['id'],f)
 elif n=='gosec':
  for f in each(files):
   r=js([exe,'-fmt=json','./...'],cwd=f.parent)
   if r.get('Golang errors'):stop('Go build dependencies required')
   for x in r.get('Issues') or []:add(x['rule_id'],x['file'],x['line'].split('-')[0])
 elif n=='playwright':
  for f in each(files):
   r=js([node,exe,'test','--config',f,'--reporter=json'],cwd=f.parent)
   if r.get('errors') or not r['stats']['expected']+r['stats']['unexpected']:stop('Tests did not run')
   for i in range(r['stats']['unexpected']):add('Failed test '+str(i+1),f)
 else:stop('No adapter')
try:scan();print(json.dumps(out))
except sp.TimeoutExpired:stop('Timed out')
except Exception as e:stop('Check failed • '+type(e).__name__)






