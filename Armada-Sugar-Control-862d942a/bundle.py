"""Build portable component archives. No user settings or host credentials."""
import ast
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import tarfile
import tempfile

root = Path(__file__).resolve().parent

out = root / 'out'
out.mkdir(parents=True, exist_ok=True)

version = json.loads((root / 'package.json').read_text())['version']
api = 1
ignore = shutil.ignore_patterns('__pycache__', '*.pyc', '.git')


def copy_plugin(target):
    src = root
    for name in ('main.py', 'package.json', 'plugin.json', 'dist/index.js'):
        path = target / name
        path.parent.mkdir(exist_ok=True, parents=True)
        shutil.copy2(src / name, path)
    shutil.copytree(src / 'py_modules', target / 'py_modules', ignore=ignore)
    if json.loads((target / 'plugin.json').read_text())['name'] != 'Armada Sugar Control':
        raise ValueError('Plugin identity mismatch')
    methods = {node.name for node in ast.walk(ast.parse((target / 'main.py').read_text()))
               if isinstance(node, ast.AsyncFunctionDef)}
    for method in ('sugar1_hardware', 'set_controller_takeover', 'get_sugar1_status'):
        if method not in methods or method not in (target / 'dist/index.js').read_text():
            raise ValueError(f'RPC mismatch: {method}')


with tempfile.TemporaryDirectory(dir=out) as tmp:
    stage = Path(tmp)
    component = 'armada-sugar-control'
    target = stage / component
    copy_plugin(target)
    entries = {}
    for p in sorted(target.rglob('*')):
        name = p.relative_to(target).as_posix()
        if p.is_symlink():
            entries[name] = {'link': os.readlink(p)}
        elif p.is_file():
            data = p.read_bytes()
            if p.suffix == '.py':
                compile(data, name, 'exec')
            entries[name] = {'sha256': hashlib.sha256(data).hexdigest(), 'mode': p.stat().st_mode & 0o777}
    manifest = {'component': component, 'version': version, 'hardware_api': api,
                'files': entries}
    (target / 'sugar1-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    name = f'{component}-{version}.tar.gz'
    def normalize(info):
        info.uid = info.gid = info.mtime = 0
        info.uname = info.gname = ''
        return info
    with (stage / name).open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode='w') as archive:
            archive.add(target, arcname=component, filter=normalize)
    digest = hashlib.sha256((stage / name).read_bytes()).hexdigest()
    (stage / name).replace(out / name)
    (out / (name + '.sha256')).write_text(f'{digest}  {name}\n')
    print(out / name)
