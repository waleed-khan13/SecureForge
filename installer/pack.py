import zipfile,os,pathlib,sys,time
P=pathlib.Path
w=P('work/portable')
k=w/'kit'
def pack(dest,folders):
 size=0;count=0;maxpath=0
 with zipfile.ZipFile(w/(dest+'.zip'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2,allowZip64=True) as z:
  for folder in folders:
   first=k/folder
   assert first.exists(),first
   for p in ([first] if first.is_file() else first.rglob('*')):
    if not p.is_file() or (folder=='runtime' and p.is_relative_to(k/'runtime/web')):continue
    name=p.relative_to(k).as_posix()
    if '.git/' in name or '__pycache__' in name or name.endswith(('.pyc','.pdb','.tmp')):continue
    if p.name.lower() in ('.env','.npmrc','.gitconfig','credentials','.netrc','unins000.dat','user.config','.pypirc','id_rsa'):raise RuntimeError(name)
    maxpath=max(maxpath,len(name))
    z.write(p,name,compress_type=zipfile.ZIP_STORED if p.suffix.lower() in {'.zip','.jar','.zap','.cab','.gz','.br','.whl','.nupkg'} or name=='WebView2.exe' else zipfile.ZIP_DEFLATED,compresslevel=2)
    size+=p.stat().st_size;count+=1
   print(folder,count,size,z.fp.tell(),maxpath,flush=True)
if __name__=='__main__':pack(sys.argv[1],sys.argv[2:])
