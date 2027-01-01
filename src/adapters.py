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
 os.environ.update(JAVA_HOME=str(runtime/'jdk'),DOTNET_ROOT=str(runtime/'dotnet'),DOTNET_NOLOGO='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',DOTNET_MULTILEVEL_LOOKUP='0',CARGO_HOME=str(root/'work/cargo'),DOTNET_CLI_HOME=str(root/'work/dotnet'),RUSTC=str(runtime/'rust/bin/rustc.exe'))
 browser=runtime/'browser/chrome-headless-shell.exe'
 if browser.is_file():os.environ['SF_BROWSER']=str(browser)
 else:os.environ.pop('SF_BROWSER',None)

web={'oxlint':'@oxlint/binding-win32-x64-msvc/oxlint.win32-x64-msvc.node','typescript-eslint':'@typescript-eslint/eslint-plugin/dist/index.js','react-hooks':'eslint-plugin-react-hooks/index.js','next-eslint':'@next/eslint-plugin-next/dist/index.js'}
spec={
 **{key:('*.js *.cjs *.mjs *.jsx *.ts *.cts *.mts *.tsx',entry) for key,entry in web.items()},
 'bandit':('*.py','Scripts/bandit.exe'),
 'eslint':('*.js *.cjs *.mjs *.ts *.tsx *.jsx *.mts *.cts','node_modules/eslint/bin/eslint.js'),
 'shellcheck':('*.sh *.bash','shellcheck.exe'),
 'hadolint':('Dockerfile Dockerfile.* *.dockerfile','hadolint.exe'),
 'checkov':('*.tf *.tf.json Dockerfile Dockerfile.* *.dockerfile *.yaml *.yml','Scripts/checkov'),
 'clang-tidy':('*.c *.cpp *.cc *.cxx','clang-tidy.exe'),
 'cppcheck':('*.cpp *.cc *.c *.cxx','cppcheck.exe'),
 'spotbugs':('*.class','spotbugs.jar'),
 'findsecbugs':('*.class','findsecbugs-plugin*.jar'),
 'phpstan':('*.php','phpstan.phar'),
 'clippy':('Cargo.toml','cargo-clippy.exe'),
 'roslyn':('*.csproj','Microsoft.CodeAnalysis.NetAnalyzers.dll'),
 'cargo-audit':('Cargo.lock','cargo-audit.exe'),
 'gosec':('go.mod','gosec.exe'),
 'playwright':('playwright.config.* *.html','node_modules/playwright/cli.js'),
 'zap':('*.har *.har.zip','zap-*.jar')}
def locate(n):
 if n in web:return runtime/'web/node_modules'/web[n]
 d=tools/n
 return next((p for p in d.rglob(spec[n][1]) if p.is_file()),None)
if __name__=='__main__' and sys.argv[1]=='catalog':
 print(json.dumps({n:str(locate(n) or '') for n in spec}));sys.exit()
n=sys.argv[1]; repo=P(sys.argv[2]);trusted=sys.argv[3]=='trusted';exe=P(sys.argv[4]) if n!='plan' else None
out=[]
def stop(s):
 print(json.dumps({'status':s}));sys.exit()
def run(args,ok=(0,),cwd=root):
 e=dict(os.environ,SF_TEST_RUNNER=str(tools/'playwright/node_modules/playwright'),GOPROXY='off',GOTOOLCHAIN='local',CHECKOV_SKIP_DOWNLOAD='true',DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONNOUSERSITE='1')
 if portable and str(args[0]) in ('java','dotnet','cargo'):
  args[0]=runtime/{'java':'jdk/bin/java.exe','dotnet':'dotnet/dotnet.exe','cargo':'rust/bin/cargo.exe'}[args[0]]
 if n=='checkov':e['GIT_PYTHON_REFRESH']='quiet'
 if n=='gosec':e['PATH']=str(tools/'gosec/go/bin')+os.pathsep+e['PATH']
 p=sp.run(list(map(str,args)),cwd=cwd,env=e,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=None if n=="eslint" or n in web else sp.PIPE,timeout=300 if n=="checkov" else 180,creationflags=sp.CREATE_NO_WINDOW)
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
def detect():
 stack=set()
 matches=set()
 for d,dirs,names in os.walk(repo):
  dirs[:]=[x for x in dirs if x.lower() not in ('.git','.svn','.venv','node_modules','target','__pycache__','.next','.nuxt','.output','.svelte-kit','.turbo','.angular','.cache','coverage','dist','build','out') and not (P(d)/x).is_symlink() and not (P(d)/x).is_junction()]
  for name in names:
   f=P(d)/name
   if f.is_symlink():continue
   if name=='package.json':
    try:
     if f.stat().st_size>2000000:continue
     data=json.loads(f.read_text(encoding='utf-8-sig'))
     deps={k for field in ['dependencies','devDependencies','peerDependencies'] for k in (data.get(field) or {})}
     if 'next' in deps:stack.update(['Next.js','React'])
     if 'react' in deps:stack.add('React')
    except (OSError,ValueError,TypeError,AttributeError):pass
   if name.startswith('next.config.'):stack.update(['Next.js','React'])
   ext=f.suffix.lower()
   if ext in ('.jsx','.tsx'):stack.add('JSX')
   if ext in ('.js','.mjs','.cjs','.jsx'):stack.add('JavaScript')
   if ext in ('.ts','.mts','.cts','.tsx'):stack.add('TypeScript')
   for k in spec.keys()-matches:
    if any(f.match(m) for m in spec[k][0].split()):matches.add(k)
 for k,label in [('bandit','Python'),('clippy','Rust'),('gosec','Go'),('roslyn','C#'),('phpstan','PHP'),('cppcheck','C/C++'),('spotbugs','Java bytecode'),('hadolint','Docker')]:
  if k in matches:stack.add(label)
 if 'Next.js' not in stack:matches.discard('next-eslint')
 if 'React' not in stack and 'JSX' not in stack:matches.discard('react-hooks')
 if 'TypeScript' not in stack:matches.discard('typescript-eslint')
 if '--generated' in sys.argv:matches.update(['eslint','oxlint'])
 return {'stack':sorted(stack),'skip':sorted(spec.keys()-matches)}
if n=='plan':
 print(json.dumps(detect()));sys.exit()
def managed_scan(project):
 import tempfile
 managed=runtime/'managed'
 tree=ET.parse(project).getroot()
 values={e.tag.split('}')[-1]:e.text or '' for e in tree.iter()}
 if any(k in values for k in ('PackageReference','ProjectReference','Reference','TargetFrameworks','Compile','FrameworkReference','Import','Analyzer')) or tree.get('Sdk')!='Microsoft.NET.Sdk':
  stop('Full project SDK and dependencies required')
 framework=values.get('TargetFramework','')
 refs=sorted(p for p in (managed/'packs').glob('*/ref/*') if p.name==framework)
 if not refs:stop('No bundled references for this target framework')
 sources=[]
 for folder,dirs,names in os.walk(project.parent):
  dirs[:]=[d for d in dirs if d.lower() not in ('bin','obj','.git','node_modules') and not (P(folder)/d).is_symlink() and not (P(folder)/d).is_junction()]
  sources.extend(P(folder)/name for name in names if name.lower().endswith('.cs') and not (P(folder)/name).is_symlink())
 if not sources:stop('No C# source files')
 with tempfile.TemporaryDirectory(dir=root/'work') as temp:
  temp=P(temp)
  if values.get('ImplicitUsings','').lower() in ('enable','true'):
   usings=temp/'GlobalUsings.g.cs'
   usings.write_text(''.join('global using '+x+';\n' for x in ('System','System.Collections.Generic','System.IO','System.Linq','System.Net.Http','System.Threading','System.Threading.Tasks')))
   sources.append(usings)
  rules=temp/'rules.ruleset'
  rules.write_text('<RuleSet Name="SecureForge" ToolsVersion="15.0"><IncludeAll Action="Warning"/></RuleSet>')
  rsp=temp/'compile.rsp'
  args=['/target:library','/nostdlib+','/out:check.dll','/utf8output','/ruleset:rules.ruleset']
  args.extend('/reference:"'+str(p)+'"' for p in refs[-1].glob('*.dll'))
  args.extend('/analyzer:"'+str(managed/name)+'"' for name in ('Microsoft.CodeAnalysis.NetAnalyzers.dll','Microsoft.CodeAnalysis.CSharp.NetAnalyzers.dll'))
  args.extend('"'+str(p)+'"' for p in sources)
  rsp.write_text('\n'.join(args),encoding='utf-8-sig')
  text,err=run([managed/'csc.exe','/noconfig','/nologo','@compile.rsp'],cwd=temp)
  if not (temp/'check.dll').is_file() or re.search(r'\b(?:AD0001|CS8032|CS8034|CS9057|CS8033)\b',text+err):
   stop('Roslyn analyzer loading failed')
  for source,line,rule in re.findall(r'(?m)^(.+?)\((\d+),\d+\): warning (\w+):',text):
   if P(source) in sources and not P(source).is_relative_to(temp):add(rule,source,line)


def scan():
 files=[];last=0
 for d,dirs,names in os.walk(repo):
  if time.monotonic()-last>.2:
   progress(d,0,0,'Finding inputs');last=time.monotonic()
  if (n=='eslint' or n in web or n in ('checkov','playwright')) and '--generated' not in sys.argv[5:]:
   dirs[:]=[x for x in dirs if x.lower() not in ('.next','.nuxt','.output','.svelte-kit','.turbo','.angular','.cache','coverage','dist','build','out')]
  dirs[:]=[x for x in dirs if x not in ('.git','.svn','.venv','node_modules','target','__pycache__') and not (P(d)/x).is_symlink() and not (P(d)/x).is_junction()]
  for x in names:
   f=P(d)/x
   if not f.is_symlink() and any(f.match(m) for m in spec[n][0].split()):files.append(f)
 if n=='typescript-eslint':files=[f for f in files if f.suffix.lower() in ('.ts','.tsx','.mts','.cts')]
 if n=='playwright':
  configs=[f for f in files if f.name.startswith('playwright.config.')]
  files=configs or files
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
    capture=f
    if f.name.lower().endswith('.har.zip'):
     import zipfile
     with zipfile.ZipFile(f) as archive:
      records=[entry for entry in archive.infolist() if entry.filename.lower().endswith('.har')]
      if len(records)!=1 or records[0].file_size>64*1024*1024:stop('Expected one HAR up to 64 MiB')
      capture=d/'recording.har'
      capture.write_bytes(archive.read(records[0]))
    config={"env":{"contexts":[{"name":"Offline","urls":["https://example.invalid"]}],"parameters":{"failOnError":True,"failOnWarning":False}},"jobs":[
      {"type":"import","parameters":{"type":"har","fileName":str(capture),"sendRequests":False}},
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
 elif n=='oxlint':
  for i in range(0,len(files),40):
   progress(files[i],i,len(files),'Batch starting at')
   r=js([node,runtime/'web/node_modules/oxlint/bin/oxlint','-c',root/'rules/oxlint.json','--disable-nested-config','--no-ignore','-f','json',*files[i:i+40]])
   if r.get('number_of_files',0)==0:stop('No files processed')
   for x in r['diagnostics']:
    add(re.sub('[()]','-',x.get('code') or 'parse').strip('-'),(root/x['filename']).resolve(),((x.get('labels') or [{}])[0].get('span') or {}).get('line'))
 elif n in web or n=='eslint':
  i=0
  while i<len(files):
   batch=[];size=0
   for f in files[i:]:
    size+=len(str(f).encode('utf-16-le'))//2+4
    if size>24000:break
    batch.append(f)
   if not batch:stop('File path too long')
   data=js([node,root/'src/lint.cjs',n,i,len(files),*batch],ok=(0,),cwd=repo)
   i+=len(batch)
   for r in data:
    for x in r['messages']:
     add(x['ruleId'] or 'ESLint parser',r['filePath'],x.get('line'))
     out[-1]['lintLevel']=x.get('severity')
 elif n=='checkov':
  processed=0
  for f in each(files):
   framework='terraform' if '.tf' in f.name else 'kubernetes' if f.suffix in ('.yaml','.yml') else 'dockerfile'
   if framework=='kubernetes' and 'apiVersion:' not in f.read_text(encoding='utf8',errors='replace'):continue
   r=js([exe.parent/'python.exe','-I',exe,'-f',f,'--framework',framework,'--skip-download','-o','json'])
   summary=r.get('summary',r)
   if summary.get('parsing_errors'):stop('Partial • configuration parsing errors')
   if not summary.get('resource_count'):continue
   processed+=1
   for x in r['results']['failed_checks']:add(x['check_id'],f,x['file_line_range'][0])
  if not processed:stop('Not applicable')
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
   if (runtime/'managed/csc.exe').is_file():
    managed_scan(f);continue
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
   if f.suffix=='.html':
    for finding in js([node,root/'src/html.cjs',f],ok=(0,)):add(finding,f)
    continue
   r=js([node,exe,'test','--config',f,'--reporter=json'],cwd=f.parent)
   if r.get('errors') or not r['stats']['expected']+r['stats']['unexpected']:stop('Tests did not run')
   for i in range(r['stats']['unexpected']):add('Failed test '+str(i+1),f)
 else:stop('No adapter')
try:scan();print(json.dumps(out))
except sp.TimeoutExpired:stop('Timed out')
except Exception as e:stop('Check failed • '+type(e).__name__)






