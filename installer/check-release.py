"""Verify a local build against the staged files and run MCP tests without any real reports."""
from pathlib import Path
from hashlib import file_digest,sha256
import zipfile,sys,subprocess,tempfile,io

root=Path(__file__).resolve().parents[1]
package=root/'dist/SecureForge-0.4.0-Dashboard-Windows-x64.zip'
def digest(stream):
    return file_digest(stream,'sha256').hexdigest().upper()

with package.open('rb') as stream:
    if digest(stream)!=package.with_suffix('.zip.sha256').read_text().split()[0].upper():
        raise ValueError('Package checksum mismatch')
with zipfile.ZipFile(package) as z:
    names=['scanners.zip','runtime.zip','app.zip','WebView2.exe','Setup.exe','START-HERE.txt','AI-Clients.txt']
    if sorted(z.namelist())!=sorted(names+['SHA256SUMS.txt']):
        raise ValueError('Unexpected archive members')
    for name in names:
        with (root/'work/portable/in'/name).open('rb') as source,z.open(name) as member:
            if digest(source)!=digest(member):
                raise ValueError(name)
        print('Verified',name,flush=True)
    with zipfile.ZipFile(io.BytesIO(z.read('app.zip'))) as app,tempfile.TemporaryDirectory(dir=root/'work') as tmp:
        exe=Path(tmp)/'SecureForge.exe'
        exe.write_bytes(app.read(exe.name))
        if sha256(exe.read_bytes()).digest()!=sha256((root/'target/release/secureforge.exe').read_bytes()).digest():
            raise ValueError('Executable differs from the tested build')
        subprocess.run([sys.executable,root/'tests/bridgecheck.py',exe],check=True,timeout=45)

