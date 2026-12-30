from pathlib import Path as P
import shutil,subprocess,sys,os,zipfile
w=P('work/portable')
for a,b in [('target/release/secureforge.exe','kit/SecureForge.exe')]+[('src/'+f,'kit/src/'+f) for f in ['metrics.js','lint.cjs','html.cjs','adapters.py','pdf.cjs']]:
 tmp=w/(b+'.next')
 shutil.copyfile(a,tmp)
 os.replace(tmp,w/b)
assert (w/'kit/runtime/web/node_modules/oxlint/bin/oxlint').is_file()
for n,extra in [('AI-Clients.txt','Access enabled means the selected report is available, not that an AI request has started. Ask your connected client to read the shared findings and save a remediation draft. Keep AI review expanded to see the draft automatically.'),('START-HERE.txt','Dashboard edition. Tool rows show live status and raw finding counts. Only native project scores count toward the percentage. The bundled tools do not currently return project-level points. Existing 0.4 installations require removal first. Back up reports before reinstalling. Saved folders are not imported automatically.')]:
 p=w/'in'/n
 if extra not in p.read_text():p.write_text(p.read_text().rstrip()+'\n\n'+extra+'\n')
with zipfile.ZipFile(w/'scanners.zip') as z:
 assert 'cache/osv-scalibr/npm/all.zip' in z.namelist(), 'Stage the npm offline database before packaging'
for script in ['assemble','distribute','check-release']:
 subprocess.run([sys.executable,'installer/'+script+'.py'],check=True)
with zipfile.ZipFile(w/'app.zip') as z:
 assert z.read('src/lint.cjs')==P('src/lint.cjs').read_bytes()
 assert z.read('src/metrics.js')==P('ui/metrics.js').read_bytes()
 assert not any(f.startswith(('reports/','work/')) for f in z.namelist())
 print('PASS dashboard assets')
