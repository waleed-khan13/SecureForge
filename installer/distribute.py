import zipfile,pathlib,hashlib,re,json
P=pathlib.Path
w=P('work/portable')
src=w/'in'
out=P('dist/SecureForge-0.4.0-Dashboard-Windows-x64.zip')
manifest=re.findall(r'"([A-F0-9]{64})"',(w/'Manifest.cs').read_text())
names=['scanners.zip','runtime.zip','app.zip','WebView2.exe','Setup.exe','START-HERE.txt','AI-Clients.txt']
assert len(manifest)==4
hashes=[]
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
 for i,n in enumerate(names):
  f=src/n
  h=hashlib.sha256()
  with f.open('rb') as a,z.open(n,'w',force_zip64=True) as b:
   while data:=a.read(1024*1024):h.update(data);b.write(data)
  digest=h.hexdigest().upper()
  if i<4:assert digest==manifest[i]
  hashes.append(digest+'  '+n)
  print(n,digest,flush=True)
 z.writestr('SHA256SUMS.txt','\n'.join(hashes)+'\n')
out.with_suffix('.zip.sha256').write_text(hashlib.file_digest(out.open('rb'),'sha256').hexdigest()+'  '+out.name+'\n')
