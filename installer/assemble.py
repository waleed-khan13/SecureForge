import zipfile, pathlib, os, hashlib, json,shutil,subprocess
P=pathlib.Path
w=P('work/portable')
kit=w/'kit'
source=w/'in'
names=['scanners.zip','runtime.zip','app.zip','WebView2.exe']
with zipfile.ZipFile(w/'app.zip','w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for f in ['SecureForge.exe','README.md','catalog.json','trust.json','fixtures','src','integrations','runtime/web']:
  d=kit/f
  for p in ([d] if d.is_file() else d.rglob('*')):
   if p.is_file() and not ("fixtures" in p.parts and "bin" in p.parts) and not {'obj','target','__pycache__','test-results'}.intersection(p.parts):
    z.write(p,p.relative_to(kit).as_posix())
hashes=[]
for name in names:
 p=w/name
 dest=source/name
 if dest.exists():
  if not os.path.samefile(p,dest):raise ValueError(name)
 else:os.link(p,dest)
 hashes.append(hashlib.file_digest(p.open('rb'),'sha256').hexdigest().upper())
(w/'Manifest.cs').write_text('class Manifest { public static string[] Files={'+','.join(map(json.dumps,names))+'}; public static string[] Hashes={'+','.join(map(json.dumps,hashes))+'}; }')
subprocess.run([r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe','/nologo','/target:winexe','/platform:x64','/optimize+','/win32icon:icons\\icon.ico','/out:'+str(source/'Setup.exe'),'/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll','/r:System.Windows.Forms.dll','/r:System.Drawing.dll','/r:Microsoft.CSharp.dll','installer\\Setup.cs',w/'Manifest.cs'],check=True)
(source/'SHA256SUMS.txt').write_text('\n'.join(h+'  '+n for h,n in zip(hashes,names))+'\n'+hashlib.file_digest((source/'Setup.exe').open('rb'),'sha256').hexdigest().upper()+'  Setup.exe\n')
print('built')

