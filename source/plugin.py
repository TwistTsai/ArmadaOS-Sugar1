"""Stage one independently built Decky release in the upstream sync slot."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import tarfile
import tempfile

root = Path(__file__).resolve().parents[1]
repo = Path(os.environ.get('SUGAR_CONTROL', root / 'Armada-Sugar-Control-862d942a')).resolve()
package = json.loads((repo / 'package.json').read_text())
assert package['name'] == 'armada-sugar-control'
name = f"armada-sugar-control-{package['version']}.tar.gz"
archive = repo / 'out' / name
checksum = archive.with_name(name + '.sha256')
if hashlib.sha256(archive.read_bytes()).hexdigest() != checksum.read_text().split()[0]:
    raise ValueError('Plugin checksum mismatch')
port = root
out = port / 'out/components'
out.mkdir(parents=True, exist_ok=True)
for f in (archive, checksum):
    shutil.copy2(f, out)
target = port / '.work/control'
with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
    with tarfile.open(archive) as tar:
        tar.extractall(tmp, filter='data')
    folder = Path(tmp) / package['name']
    data = json.loads((folder / 'sugar1-manifest.json').read_text())
    if data['hardware_api'] != 1 or data['version'] != package['version']:
        raise ValueError('Incompatible hardware API or version')
    if target.exists():
        target.rename(Path(tmp) / 'previous')
    folder.rename(target)
