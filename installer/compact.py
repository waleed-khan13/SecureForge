"""Repack verified payloads as uncompressed ZIPs inside a single solid archive."""
from pathlib import Path as P
import shutil,zipfile,subprocess,hashlib,json,os
src=P('work/portable/in')
w=P('work/compact')
d=w/'bundle'
d.mkdir(exist_ok=True)
names=['scanners.zip','runtime.zip','app.zip','WebView2.exe']
for n in names[:2]:
 with zipfile.ZipFile(src/n) as a, zipfile.ZipFile(d/n,'w',allowZip64=True) as b:
  for f in a.infolist():
   with a.open(f) as r,b.open(f.filename,'w',force_zip64=f.file_size>=2**31-1) as t:shutil.copyfileobj(r,t,1024*1024)
 print(n,(d/n).stat().st_size,flush=True)
for n in names[2:]+['AI-Clients.txt','START-HERE.txt']:shutil.copyfile(src/n,d/n)
hashes=[hashlib.file_digest((d/n).open('rb'),'sha256').hexdigest().upper() for n in names]
(w/'Manifest.cs').write_text('class Manifest { public static string[] Files={'+','.join(map(json.dumps,names))+'}; public static string[] Hashes={'+','.join(map(json.dumps,hashes))+'}; }')
subprocess.run([r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe','/nologo','/target:winexe','/platform:x64','/optimize+','/win32icon:icons\\icon.ico','/out:'+str(d/'Setup.exe'),'/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll','/r:System.Windows.Forms.dll','/r:System.Drawing.dll','/r:Microsoft.CSharp.dll','installer\\Setup.cs',w/'Manifest.cs'],check=True)
dest=P('dist/SecureForge-0.4-Dashboard-x64.7z').resolve()
exe=(w/'node_modules/7zip-bin/win/x64/7za.exe').resolve()
assert not dest.exists()
subprocess.run([exe,'a','-t7z','-mx=5','-md=64m','-mmt=4','-ms=on',dest,*names,'Setup.exe','AI-Clients.txt','START-HERE.txt'],cwd=d,check=True)
print('bytes',dest.stat().st_size,flush=True)
subprocess.run([exe,'t',dest],check=True)
dest.with_suffix('.7z.sha256').write_text(hashlib.file_digest(dest.open('rb'),'sha256').hexdigest()+'  '+dest.name+'\n')
