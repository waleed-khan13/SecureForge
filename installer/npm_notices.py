"""Resolve the Web24 npm manifest list against files in the actual bundle."""
import csv
import hashlib
import io
import json
from pathlib import PurePosixPath
import zipfile


def create(bundle):
    prefix = 'integrations/licenses/'
    web = 'runtime/web/node_modules/'
    with (zipfile.ZipFile(bundle/'app.zip') as app,
          zipfile.ZipFile(bundle/'scanners.zip') as scanners):
        rows = list(csv.DictReader(io.StringIO(app.read(prefix+'npm.csv').decode('utf-8-sig'))))
        if len(rows) != 253 or len({r['Path'] for r in rows}) != len(rows):
            raise ValueError('Review the new npm inventory')
        index = {}
        for z in (app, scanners):
            for name in z.namelist():
                p = PurePosixPath(name)
                if p.name.lower().startswith(('license', 'notice')):
                    index.setdefault(str(p.parent), []).append(name)

        def read(name):
            return (app if name.startswith(web) else scanners).read(name)

        lines = ['Web24 npm attributions', '',
                 'Paths are relative to the installation folder.',
                 'Each entry references the accompanying license or copyright text.',
                 'The hashes identify the referenced files.', '',
                 'caniuse-lite by Ben Briggs and contributors uses Can I use data by Alexis Deveria and contributors.',
                 'https://github.com/browserslist/caniuse-lite | https://caniuse.com/',
                 'The bundled data is the compact npm version. SecureForge makes no further edits.',
                 'https://creativecommons.org/licenses/by/4.0/', '',
                 'natural-compare | Copyright (c) 2012-2015 Lauri Rooden',
                 'MIT License']
        mit = read(web+'oxlint/LICENSE').decode()
        lines.append(mit[mit.index('Permission is hereby granted'):])
        for row in rows:
            path = row['Path']
            parent = str(PurePosixPath(path).parent)
            pkg = json.loads(read(path))
            name = pkg['name']
            if (name, pkg['version']) != (row['Package'], row['Version']):
                raise ValueError(path)
            refs = list(index.get(parent, []))
            if name in ('natural-compare', 'imurmurhash', '@humanfs/types'):
                refs.append(parent+'/README.md')
            if name == '@humanfs/types':
                refs.append(web+'@humanfs/core/LICENSE')
            if name == '@oxlint/binding-win32-x64-msvc':
                if pkg['version'] != json.loads(read(web+'oxlint/package.json'))['version']:
                    raise ValueError('Different Oxlint versions')
                refs.append(web+'oxlint/LICENSE')
            if not refs:
                raise ValueError('Missing reference for '+path)
            lines.append(f"\n{name} {pkg['version']} | {row['Declared license']} | {parent}")
            for ref in refs:
                lines.append(f'  {ref}  {hashlib.sha256(read(ref)).hexdigest()}')
        return '\n'.join(lines)+'\n'
