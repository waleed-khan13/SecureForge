from pathlib import Path as P
import shutil,subprocess,sys,os,zipfile
w=P('work/portable')
for n in ['installer/distribute.py','installer/check-release.py']:
 p=P(n);p.write_text(p.read_text().replace('0.4.0-Windows-x64.zip','0.4.0-Dashboard-Windows-x64.zip'))
for a,b in [('target/release/secureforge.exe','kit/SecureForge.exe')]+[('src/'+f,'kit/src/'+f) for f in ['metrics.js','adapters.py','pdf.cjs']]:
 tmp=w/(b+'.next')
 shutil.copyfile(a,tmp)
 os.replace(tmp,w/b)
for n,extra in [('AI-Clients.txt','Access enabled means the selected report is available, not that an AI request has started. Ask your connected client to read the shared findings and save a remediation draft. Keep AI review expanded to see the draft automatically.'),('START-HERE.txt','Dashboard edition. Tool rows show live status and raw finding counts. Only native project scores count toward the percentage. The bundled tools do not currently return project-level points. Existing 0.4 installations require removal first. Back up reports before reinstalling. Saved folders are not imported automatically.')]:
 p=w/'in'/n
 if extra not in p.read_text():p.write_text(p.read_text().rstrip()+'\n\n'+extra+'\n')
for script in ['assemble','distribute','check-release']:
 subprocess.run([sys.executable,'installer/'+script+'.py'],check=True)
with zipfile.ZipFile(w/'app.zip') as z:
 assert z.read('src/metrics.js')==P('ui/metrics.js').read_bytes()
 assert not any(f.startswith(('reports/','work/')) for f in z.namelist())
 print('PASS dashboard assets')
