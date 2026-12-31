"""Check only the ARM64 system and assembly files used for local builds."""
import hashlib
import json
from pathlib import Path
import sys

cache = Path(sys.argv[1])
sums = {}
for line in (cache / 'SHA256SUMS').read_text().splitlines():
    digest, name = line.split('  ', 1)
    sums[name.removeprefix('./')] = digest


def check(name, digest=None):
    path = cache / name
    with path.open('rb') as file:
        actual = hashlib.file_digest(file, 'sha256').hexdigest()
    if actual != sums[name] or digest is not None and actual != digest:
        raise ValueError(f'Bad checksum for {name}')
    return path


def blob(item):
    algorithm, digest = item['digest'].split(':')
    if algorithm != 'sha256' or len(digest) != 64 or not digest.isalnum():
        raise ValueError(item['digest'])
    return check(f'images/blobs/sha256/{digest}', digest)


for name in ('UPSTREAM', 'OS_VERSION', 'assembly.tar.zst', 'images/oci-layout'):
    check(name)
index = json.loads(check('images/index.json').read_bytes())
entry, = [m for m in index['manifests']
          if m['annotations']['org.opencontainers.image.ref.name'] == 'armada-sugar1:dev']
manifest = json.loads(blob(entry).read_bytes())
if json.loads(blob(manifest['config']).read_bytes())['architecture'] != 'arm64':
    raise ValueError('Expected ARM64 system')
for layer in manifest['layers']:
    blob(layer)
print('Verified ARM64 system and assembly inputs')
