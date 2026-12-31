"""Prepare the offline source-analysis profile from verified local inputs."""
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

PACKAGES = {
    'microsoft.net.compilers.toolset.5.0.0.nupkg':
        'e3f0207e7a8caf2cf79ad8f276eb20b2b880b3a7bb0e8ad27b4d3183d0a81627',
    'microsoft.codeanalysis.netanalyzers.10.0.100.nupkg':
        '4d5ab69af869ba79bc867cff0453dcb75ea94257ff2ef2a6a03805c88cab6486',
}


def prepare(bundle, inputs):
    """Requires a fresh extracted seed. Never edit the seed archive itself."""
    for name, sha in PACKAGES.items():
        if hashlib.sha256((inputs / name).read_bytes()).hexdigest() != sha:
            raise ValueError(name)
    tmp = inputs / 'reduced.zip'
    compiler = 'runtime/managed/'
    with zipfile.ZipFile(bundle/'runtime.zip') as old, zipfile.ZipFile(tmp, 'x') as new:
        for member in old.infolist():
            n = member.filename
            if n.startswith('runtime/git/'):
                continue
            if n.startswith('runtime/dotnet/'):
                # Only the managed reference assemblies and their terms are retained.
                if not n.startswith('runtime/dotnet/packs/Microsoft.NETCore.App.Ref/'):
                    continue
                if '/ref/' not in n and not n.lower().endswith(('license.txt','thirdpartynotices.txt')):
                    continue
                n = compiler+'packs/'+n.split('Microsoft.NETCore.App.Ref/')[1]
            with old.open(member) as stream, new.open(n,'w',force_zip64=True) as target:
                shutil.copyfileobj(stream,target,1024*1024)
        for package in PACKAGES:
            with zipfile.ZipFile(inputs/package) as z:
                for path in z.namelist():
                    leaf = Path(path).name
                    if path.startswith('tasks/net472/') and path.count('/') == 2 and (
                            leaf in ('csc.exe','csc.exe.config','Microsoft.CodeAnalysis.dll',
                                     'Microsoft.CodeAnalysis.CSharp.dll') or
                            (leaf.startswith('System.') and leaf.endswith('.dll'))):
                        new.writestr(compiler+leaf,z.read(path))
                    elif path.endswith(('/Microsoft.CodeAnalysis.NetAnalyzers.dll',
                                        '/Microsoft.CodeAnalysis.CSharp.NetAnalyzers.dll')):
                        new.writestr(compiler+leaf,z.read(path))
                    elif leaf.lower().startswith('thirdpartynotices') or leaf.endswith('.nuspec'):
                        new.writestr('integrations/licenses/'+package+'/'+leaf,z.read(path))
        mit = Path('LICENSE').read_text(encoding='utf-8')
        mit = mit[mit.index('Permission is hereby granted'):]
        new.writestr('integrations/licenses/managed-MIT.txt',
                     'Roslyn compiler and .NET analyzers (see managed-inputs.json)\n'
                     'MIT License\nCopyright (c) Microsoft Corporation. All rights reserved.\n\n'+mit)
        new.writestr('integrations/licenses/managed-inputs.json',json.dumps(PACKAGES,indent=2))
        for name in ('csc.exe','Microsoft.CodeAnalysis.NetAnalyzers.dll',
                     'Microsoft.CodeAnalysis.CSharp.NetAnalyzers.dll'):
            new.getinfo(compiler+name)
    tmp.replace(bundle/'runtime.zip')


def update_scanners(bundle, inputs):
    # Keep the original catalog path and bind it to the managed analyzer.
    path = 'tools/roslyn/analyzers/Microsoft.CodeAnalysis.NetAnalyzers.dll'
    with zipfile.ZipFile(bundle/'runtime.zip') as runtime:
        analyzer = runtime.read('runtime/managed/Microsoft.CodeAnalysis.NetAnalyzers.dll')
    temp = inputs/'scanners-next.zip'
    with zipfile.ZipFile(bundle/'scanners.zip') as old, zipfile.ZipFile(temp,'x') as new:
        for entry in old.infolist():
            if entry.filename.startswith('tools/roslyn/'):
                continue
            with old.open(entry) as stream, new.open(entry.filename,'w',force_zip64=True) as target:
                shutil.copyfileobj(stream,target,1024*1024)
        new.writestr(path,analyzer)
    temp.replace(bundle/'scanners.zip')
    return hashlib.sha256(analyzer).hexdigest()
