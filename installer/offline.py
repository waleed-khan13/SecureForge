"""Build an internal, unsigned Web24 candidate from a pinned offline seed."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile

import npm_notices
import portable_runtime

SEED = 'ed0adb5b608103983c9a3d5568ae7621bdd4c793d998100df062b0f4f7ce4b12'
PAYLOAD = ['scanners.zip', 'runtime.zip', 'app.zip', 'WebView2.exe']


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify(bundle):
    with (zipfile.ZipFile(bundle/'app.zip') as app,
          zipfile.ZipFile(bundle/'runtime.zip') as runtime,
          zipfile.ZipFile(bundle/'scanners.zip') as scanners):
        trust = json.loads(app.read('trust.json'))
        paths = json.loads(app.read('catalog.json'))
        for name in ('osv-scanner', 'gitleaks', 'trivy', 'opengrep'):
            paths[name] = f'tools/{name}/{name}.exe'
        if len(trust) != 24 or trust.keys() != paths.keys():
            raise ValueError('Unexpected tool set')
        for name, path in paths.items():
            path = path.replace('\\', '/')
            archive, = [z for z in (app, runtime, scanners) if path in z.NameToInfo]
            with archive.open(path) as stream:
                if hashlib.file_digest(stream, 'sha256').hexdigest() != trust[name]:
                    raise ValueError(name)
        print('Verified 24 tool entry points')
        for archive in (app, runtime, scanners):
            if archive.testzip() is not None:
                raise ValueError(archive.filename)
        app.getinfo('integrations/licenses/Notices-found.zip')


def build(root):
    parts = root/'parts'
    seed = root/'seed.7z'
    with seed.open('xb') as out:
        for i in range(1, 38):
            out.write((parts/f'web24.7z.{i:03}').read_bytes())
    if digest(seed) != SEED:
        raise ValueError('Offline seed checksum mismatch')
    bundle = root/'bundle'
    bundle.mkdir()
    subprocess.run(['7z', 'x', seed, '-o'+str(bundle)], check=True)
    seed.unlink()
    package(root, bundle, Path('target/release/secureforge.exe'))


def package(root, bundle, desktop, pack=True):
    managed_hash = None
    if os.environ.get('SF_MANAGED_INPUTS'):
        inputs = Path(os.environ['SF_MANAGED_INPUTS']).resolve()
        portable_runtime.prepare(bundle, inputs)
        managed_hash = portable_runtime.update_scanners(bundle, inputs)
    guide = bundle/'START-HERE.txt'
    guide.write_text(guide.read_text(encoding='utf-8').replace(
        'Extract the entire ZIP into a short local folder.',
        'Extract the entire 7z archive into a short local folder.') +
        '\nInternal evaluation only. Redistribution review is pending. '
        'See integrations/licenses after installation.\n', encoding='utf-8')
    if managed_hash:
        with guide.open('a', encoding='utf-8') as stream:
            stream.write('Managed source profile. Local scanning does not require Git. '
                         'Online cloning uses Git for Windows installed in Program Files. '
                         'Roslyn analyzes simple net10.0 source projects without MSBuild. '
                         'Other targets and custom dependencies may require a full SDK.\n')
    notices = npm_notices.create(bundle)
    replacements = {'SecureForge.exe': desktop,
                    'integrations/PRIVACY.md': 'PRIVACY.md',
                    'integrations/CODE_SIGNING.md': 'CODE_SIGNING.md',
                    'integrations/licenses/SecureForge-MIT.txt': 'LICENSE'}
    for name in ('adapters.py', 'html.cjs', 'lint.cjs', 'metrics.js', 'pdf.cjs'):
        replacements['src/'+name] = 'src/'+name
    with (zipfile.ZipFile(bundle/'app.zip') as old,
          zipfile.ZipFile(root/'new.zip', 'x', zipfile.ZIP_DEFLATED) as new):
        new.writestr('integrations/licenses/npm-notices.txt', notices)
        new.write('installer/source-candidates.json', 'integrations/licenses/source-candidates.json')
        for entry in old.infolist():
            if entry.filename in ('integrations/licenses/npm-notices.txt',
                                  'integrations/licenses/source-candidates.json'):
                continue
            if managed_hash and entry.filename == 'trust.json':
                trust = json.loads(old.read(entry))
                trust['roslyn'] = managed_hash
                new.writestr('trust.json',json.dumps(trust))
            elif entry.filename not in replacements:
                new.writestr(entry, old.read(entry))
        for name, source in replacements.items():
            new.write(source, name)
    (root/'new.zip').replace(bundle/'app.zip')
    verify(bundle)
    with zipfile.ZipFile(bundle/'app.zip') as app:
        for name, source in replacements.items():
            if app.read(name) != Path(source).read_bytes():
                raise ValueError(name)
    compile_setup(root, bundle, pack)


def compile_setup(root, bundle, pack, *, public_terms=None):
    flags = []
    if public_terms is not None:
        path = Path(public_terms).resolve(strict=True)
        if not path.read_text(encoding='utf-8-sig').strip() or ',' in str(path):
            raise ValueError('Invalid distribution terms file')
        flags = ['/define:PUBLIC_TERMS', '/resource:'+str(path)+',DistributionTerms.txt']
    files = PAYLOAD.copy()
    vc = bundle / 'vc_redist.x64.exe'
    if vc.exists():
        if digest(vc).upper() != '7ACA0477C32519E54D888102ECF02495C8C05F83D61858A73BF75958DDC29835':
            raise ValueError('Unexpected Microsoft VC++ x64 runtime. Expected 14.52.37025.0.')
        for name in ('scanners.zip', 'runtime.zip', 'app.zip'):
            with zipfile.ZipFile(bundle/name) as z:
                if any(Path(n).name.lower().startswith(('vcruntime140', 'msvcp140', 'concrt140'))
                       and n.lower().endswith('.dll') for n in z.namelist()):
                    raise ValueError('Unexpected app-local VC runtime in '+name)
        files.append(vc.name)
        flags.append('/define:OFFICIAL_VC')
    elif public_terms is not None:
        raise ValueError('Public setup requires the verified offline VC++ redistributable')
    hashes = {n: digest(bundle/n).upper() for n in files}
    manifest = root/'Manifest.cs'
    manifest.write_text('class Manifest { public static string[] Files={' +
                        ','.join(map(json.dumps, files)) +
                        '}; public static string[] Hashes={' +
                        ','.join(map(json.dumps, hashes.values())) + '}; }')
    refs = ['System.IO.Compression', 'System.IO.Compression.FileSystem',
            'System.Windows.Forms', 'System.Drawing', 'Microsoft.CSharp']
    subprocess.run([r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe',
                    '/nologo', *flags, '/target:winexe', '/platform:x64', '/optimize+',
                    '/win32icon:'+str(Path('icons/icon.ico').resolve()), '/out:'+str(bundle/'Setup.exe'),
                    *['/r:'+r+'.dll' for r in refs], Path('installer/Setup.cs').resolve(), manifest],
                   check=True)
    if pack:
        archive(root, bundle, hashes)


def archive(root, bundle, hashes):
    output = root/'output'
    output.mkdir()
    dest = output/'SecureForge-Web24-Unsigned-Beta-x64.7z'
    subprocess.run(['7z', 'a', '-t7z', '-mx=1', '-md=32m', '-mmt=4', '-ms=on',
                    dest, *hashes, 'Setup.exe', 'AI-Clients.txt', 'START-HERE.txt'],
                   cwd=bundle, check=True)
    subprocess.run(['7z', 't', dest], check=True)
    if dest.stat().st_size >= 2**31:
        raise ValueError('Archive exceeds release asset limit')
    sha = digest(dest)
    dest.with_suffix('.7z.sha256').write_text(sha+'  '+dest.name+'\n')
    record = dict(public_distribution='HOLD', seed=SEED, archive=sha,
                  source=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
                  setup=digest(bundle/'Setup.exe'), payload=hashes, tool_count=24)
    (output/'build.json').write_text(json.dumps(record, indent=2))


if __name__ == '__main__':
    build(Path(os.environ['RUNNER_TEMP']).resolve())
