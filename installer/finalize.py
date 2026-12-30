import json,hashlib,shutil,os
from pathlib import Path as P
kit=P('work/portable/kit')
for n in ['src/adapters.py','src/pdf.cjs','src/metrics.js','src/lint.cjs','src/html.cjs','README.md','integrations/README.md']:
 (kit/n).parent.mkdir(exist_ok=True,parents=True)
 shutil.copyfile(n,kit/n)
shutil.copyfile('target/release/secureforge.exe',kit/'SecureForge.exe')
cat={n:str((P.cwd()/p).relative_to(P.cwd())) for n,p in json.loads(P('catalog.json').read_text()).items()}
for name,p in cat.items():assert (kit/p).is_file(),p
(kit/'catalog.json').write_text(json.dumps(cat))
shutil.copyfile('trust.json',kit/'trust.json')
for n,digest in json.loads(P('trust.json').read_text()).items():
 p=kit/cat.get(n,'tools/'+n+'/'+n+'.exe')
 assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==digest,n
print('Verified pinned entries')
