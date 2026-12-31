"""Run against an extracted internal candidate, without running the installer."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path


def check(bundle):
    with (zipfile.ZipFile(bundle/'app.zip') as app,
          zipfile.ZipFile(bundle/'runtime.zip') as runtime,
          zipfile.ZipFile(bundle/'scanners.zip') as scanners):
        paths = {}
        for z in (app, runtime, scanners):
            for p in z.namelist():
                norm = p.replace('\\', '/').casefold()
                if norm.startswith(('runtime/git/', 'runtime/dotnet/')):
                    raise ValueError(p)
                if norm.endswith(('/coreclr.dll', '/dotnet.exe', '/git.exe')):
                    raise ValueError(p)
                if norm in paths and not norm.endswith('/'):
                    raise ValueError('Duplicate path '+p)
                paths[norm] = z
        hashes = json.loads(app.read('trust.json'))
        catalog = json.loads(app.read('catalog.json'))
        for name in ('osv-scanner','gitleaks','trivy','opengrep'):
            catalog[name] = f'tools/{name}/{name}.exe'
        if len(hashes) != 24 or hashes.keys() != catalog.keys():
            raise ValueError('Unexpected tool set')
        for name, rel in catalog.items():
            rel = rel.replace('\\', '/')
            with paths[rel.casefold()].open(rel) as f:
                if hashlib.file_digest(f, 'sha256').hexdigest() != hashes[name]:
                    raise ValueError(name)
        for name in ('csc.exe','Microsoft.CodeAnalysis.CSharp.NetAnalyzers.dll',
                     'Microsoft.CodeAnalysis.NetAnalyzers.dll'):
            runtime.getinfo('runtime/managed/'+name)
        if hashlib.sha256(runtime.read('runtime/managed/Microsoft.CodeAnalysis.NetAnalyzers.dll')).hexdigest() != hashes['roslyn']:
            raise ValueError('Analyzer mismatch')
        runtime.getinfo('integrations/licenses/managed-MIT.txt')
    print('Verified 24 entry points, managed compiler, notices and runtime exclusions')


if __name__ == '__main__':
    check(Path(sys.argv[1]))
