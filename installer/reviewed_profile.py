"""Repackage the pinned managed candidate for internal offline validation."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile
import offline

JRE = '739d8f2fd286dc2736d55cc8c9260980baefd275ad48cda242335bb0f08e0795'
SOURCE = '8f1f079f28e006318c4f79f0736dbc1300cb4a07f8b7e3ff4d8efc3ef914ea73'
INFO = """SecureForge Web24 | Internal Windows x64 candidate
Extract all seven files into a short local directory and run Setup.exe.
The installer includes all 24 checks and offline database snapshots.
Requires Microsoft Edge on Windows. Online cloning needs Git for Windows.
Select a reviewed local project. Only enable trusted checks for trusted code.
The managed Roslyn profile supports simple net10.0 projects without MSBuild.
Trivy covers GitHub Security Advisory language feeds and secret checks only.
OS vendor feeds and other Trivy sources are excluded. See integrations/licenses.
Older advisories and unavailable prerequisites may affect coverage.
This unsigned package is for internal testing. Distribution review is open.
"""
CREDITS = """Trivy language advisory snapshot
Adapted from Aqua Security Trivy DB https://github.com/aquasecurity/trivy-db
and GitHub Advisory Database https://github.com/github/advisory-database
GitHub Advisory Database contributors, CC BY 4.0
https://creativecommons.org/licenses/by/4.0/
The snapshot is limited to GHSA language feeds. Only version ranges,
identifiers, GHSA severity and scoring are included. Advisory identifiers
link to original records through https://github.com/advisories/
See Advisory-notices.zip for additional OSV and RustSec terms.
Eclipse Temurin 17.0.21.1+2 Windows x64 JRE. Vendor legal files are
retained in runtime/jdk/legal. Source SHA-256 """ + SOURCE + """
https://github.com/adoptium/temurin17-binaries/releases/tag/jdk-17.0.21.1%2B2
"""


def rebuild(folder, packages, credits):
    bundle = folder/'package'
    jre = packages/'OpenJDK17U-jre_x64_windows_hotspot_17.0.21.1_2.zip'
    source = packages/'OpenJDK17U-jdk-sources_17.0.21.1_2.tar.gz'
    if offline.digest(jre) != JRE or offline.digest(source) != SOURCE:
        raise ValueError('Unexpected Java artifacts')
    replace = {'src/adapters.py':Path('src/adapters.py'), 'src/html.cjs':Path('src/html.cjs'),
               'integrations/licenses/Advisory-notices.zip':credits,
               'cache/trivy/db/trivy.db':folder/'filtered.db'}
    for name in ['runtime.zip','app.zip','scanners.zip']:
        tmp = folder/('next-'+name)
        with zipfile.ZipFile(bundle/name) as old, zipfile.ZipFile(tmp,'x') as new:
            for entry in old.infolist():
                n = entry.filename
                if n.startswith(('runtime/jdk/', 'runtime/browser/')):
                    continue
                if n in replace:
                    new.write(replace[n],n)
                    continue
                with old.open(entry) as src, new.open(entry,'w') as dst:
                    shutil.copyfileobj(src,dst,1024*1024)
            if name == 'runtime.zip':
                with zipfile.ZipFile(jre) as z:
                    for file in z.namelist():
                        if file.endswith('/'):
                            continue
                        prefix, rel = file.split('/',1)
                        if prefix != 'jdk-17.0.21.1+2-jre' or '..' in rel.split('/'):
                            raise ValueError(file)
                        new.writestr('runtime/jdk/'+rel,z.read(file))
                new.getinfo('runtime/jdk/bin/java.exe')
            if name == 'app.zip':
                new.write(credits,'integrations/licenses/Advisory-notices.zip')
                new.writestr('integrations/licenses/Feed-and-Java.txt',CREDITS)
        tmp.replace(bundle/name)
        print('Prepared',name,flush=True)
    (bundle/'START-HERE.txt').write_text(INFO,encoding='utf8')
    offline.verify(bundle)
    offline.compile_setup(folder,bundle,False)


if __name__ == '__main__':
    rebuild(*(Path(arg).resolve() for arg in sys.argv[1:]))
