from pathlib import Path as P
import os,shutil,json,re,hashlib,time
root=P.cwd()
stage=root/'work/portable/kit'
stage.mkdir(exist_ok=True)
home=P.home()
local=P(os.environ['LOCALAPPDATA'])
def install(src,dst,exclude=()):
 src=P(src); dst=stage/dst
 def link(a,b):
  if b.exists():return
  b.parent.mkdir(parents=True,exist_ok=True)
  try:os.link(a,b)
  except OSError:shutil.copyfile(a,b)
 if src.is_file():link(src,dst);return
 assert src.is_dir(),src
 for d,dirs,files in os.walk(src):
  dirs[:]=[x for x in dirs if x not in ('__pycache__','.git','.staging','.cache','.npm','.ssh','test-results')+exclude and not (P(d)/x).is_symlink() and not (P(d)/x).is_junction()]
  for f in files:
   if f.endswith(('.pyc','.pdb','.log','.bak')) or f in ('.env','.npmrc','.gitconfig','pyvenv.cfg','direct_url.json','activate','activate.bat','activate.ps1','activate_this.py','activate.csh','activate.fish','activate.nu')+exclude: continue
   a=P(d)/f
   if a.is_symlink(): continue
   link(a,dst/a.relative_to(src))
def runtimes():
 for n,py in [('bandit',local/'Programs/Python/Python313'),('checkov',P(os.environ['APPDATA'])/'uv/python/cpython-3.12.13-windows-x86_64-none')]:
  dest='tools/'+n+'/Scripts/'
  for f in [py/'python.exe',py/'LICENSE.txt',*py.glob('*.dll')]:install(f,dest+f.name)
  install(py/'DLLs',dest+'DLLs')
  install(py/'Lib',dest+'Lib',('site-packages','test','idlelib','tkinter','ensurepip'))
  install('tools/'+n+'/Lib/site-packages',dest+'Lib/site-packages',('clang_tidy','clang_tidy-23.1.8.dist-info'))
  print('staged',n,flush=True)
  if n=='checkov':install('tools/checkov/Scripts/checkov',dest+'checkov')
  else:install('tools/bandit/Scripts/bandit.exe',dest+'bandit.exe')
 for x in sorted(P('tools').iterdir()):
  if x.name.startswith('.') or x.name in ('bandit','checkov'):continue
  install(x,x);print(x,flush=True)
 install(local/'trivy/db','cache/trivy/db')
 install(local/'osv-scalibr/PyPI/all.zip','cache/osv-scalibr/PyPI/all.zip')
 install(local/'osv-scalibr/npm/all.zip','cache/osv-scalibr/npm/all.zip')
 install('work/advisory-db','work/advisory-db')
 install('rules','rules')
 install('runtime/web','runtime/web')
 install('fixtures','fixtures',('obj','bin','target','test-results'))
 install('C:/Program Files/nodejs/node.exe','runtime/node/node.exe')
 install('C:/Program Files/Microsoft/jdk-17.0.16.8-hotspot','runtime/jdk',('jmods','src.zip','demo','sample','man'))
 install('C:/Program Files/dotnet','runtime/dotnet',('sdk-manifests','templates','metadata','sdk-advertising'))
 rust=home/'.rustup/toolchains/stable-x86_64-pc-windows-msvc'
 for folder in ['lib','bin','libexec','etc']:
  if (rust/folder).exists():install(rust/folder,'runtime/rust/'+folder)
 install(rust/'share/doc/rust/COPYRIGHT.html','runtime/rust/COPYRIGHT.html') if (rust/'share/doc/rust/COPYRIGHT.html').exists() else None
 install('C:/Program Files/Git','runtime/git',('etc','dev','tmp','doc','mingw32','ssl.old','unins000.exe','unins000.dat','unins000.msg','install-options.txt','post-install.bat','cmd-askpass.exe'))
 install('C:/Program Files/Git/mingw64/etc/ssl','runtime/git/mingw64/etc/ssl') if P('C:/Program Files/Git/mingw64/etc/ssl').is_dir() else None
 install(local/'ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-win64','runtime/browser')
 print('staging complete',flush=True)
if __name__=='__main__':runtimes()
