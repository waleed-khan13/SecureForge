import sys, pathlib, subprocess, json, tempfile,shutil
exe=pathlib.Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
 d=pathlib.Path(tmp)
 shutil.copy(exe,d/'SecureForge.exe')
 (d/'workspace.txt').write_text(str(d))
 r=d/'reports';r.mkdir()
 stamp='1999999999999999999'
 (r/(stamp+'.json')).write_text(json.dumps({'repository':'SECRET-PATH','scans':[{'name':'trivy','items':[],'status':'Completed'}],'grouped':[{'id':'CVE-2026-12345','tools':['trivy'],'file':'SECRET-PATH'}]}))
 proc=subprocess.Popen([d/'SecureForge.exe','--mcp'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8')
 def ask(method,params):
  proc.stdin.write(json.dumps({'jsonrpc':'2.0','id':5,'method':method,'params':params})+'\n');proc.stdin.flush()
  reply=proc.stdout.readline()
  assert reply and 'SECRET-PATH' not in reply,repr(reply)
  return json.loads(reply)['result']
 def call(name,**kw):return ask('tools/call',{'name':name,'arguments':kw})
 try:
  assert ask('initialize',{'protocolVersion':'2025-06-18'})['serverInfo']['name']=='SecureForge'
  assert len(ask('tools/list',{})['tools'])==3
  assert call('shared_findings')['isError']
  (r/'ai-share.txt').write_text(stamp)
  assert 'CVE-2026-12345' in str(call('shared_findings'))
  assert call('save_review_draft',report='bad',text='Test')['isError']
  assert not call('save_review_draft',report=stamp,text='Private test').get('isError')
  assert call('save_review_draft',report=stamp,text='Replacement')['isError']
  assert (r/(stamp+'.draft')).read_text()=='Private test'
  (r/'ai-share.txt').unlink()
  assert call('shared_findings')['isError']
  print('PASS: handshake, three tools, default deny, redaction, selected report, stale ID rejection, draft, overwrite rejection, revoke')
 finally:
  proc.stdin.close();proc.wait(10)

