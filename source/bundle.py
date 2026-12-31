"""Build portable component archives. No user settings or host credentials."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import tarfile
import tempfile

root = Path(__file__).resolve().parents[1]
port = root
out = port / 'out/components'
out.mkdir(parents=True, exist_ok=True)

version = (root / 'VERSION').read_text().strip()
api = 1
ignore = shutil.ignore_patterns('__pycache__', '*.pyc', '.git')


def copy_runtime(target):
    for name in ('etc/armada', 'etc/systemd/system', 'home/.local/lib', 'home/.config/systemd/user'):
        shutil.copytree(port / 'overlay' / name, target / name, symlinks=True, ignore=ignore)
    for name in ('libexec/armada/armada-control', 'libexec/armada/armada-powerd',
                 'libexec/armada/device-env', 'lib/armada/devices/onexsugar-sugar1.conf',
                 'share/armada-rgb/profiles.json'):
        path = target / 'usr' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(port / 'runtime' / path.name, path)


with tempfile.TemporaryDirectory(dir=out) as tmp:
    stage = Path(tmp)
    component = 'sugar1-runtime'
    target = stage / component
    copy_runtime(target)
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
                'upstream': (root / 'source/UPSTREAM').read_text().strip(), 'files': entries}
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
