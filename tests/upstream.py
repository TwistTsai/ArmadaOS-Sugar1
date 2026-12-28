"""Check OCI deployment references and device delta coverage without the network."""
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

src = Path('upstream')
subprocess.run(['sha256sum', '--check', '--quiet', src / 'SHA256SUMS'], check=True)
entries, attrs, groups = json.load(gzip.open(src / 'layout.json.gz'))
objects = set()
for name, entry in entries.items():
    path = Path(name)
    assert path.parts[0] in {'p1-root', 'p2-root', 'p3-root'} and '..' not in path.parts
    assert len(path.parts) == 2 or entries[str(path.parent)][0] == 'd'
    if entry[0] == 'h':
        assert entries[entry[1]][0] == 'f'
    elif entry[0] == 'f':
        objects.add(entry[2])
    else:
        assert entry[0] in ('s', 'd')
for group, hashes in groups.items():
    assert (src / (group + '.delta')).is_file()
    assert set(hashes) <= objects
    objects.difference_update(hashes)
assert len(objects) > 100000
assert not any(n.endswith('/KERNEL') or n.endswith('/initramfs-7.2.6.img') for n in entries)
commit = (src / 'OSTREE_COMMIT').read_text().strip()
deploy = f'p3-root/ostree/deploy/default/deploy/{commit}.0'
for path in ('usr/lib/modules/7.2.6/initramfs.img', 'usr/libexec/armada/armada-boot-update',
             'usr/lib/armada/supported-dtbs', 'etc/armada/sugar1-client'):
    assert deploy + '/' + path in entries
for name in json.loads((src / 'modes.json').read_text()):
    assert name in entries
for line in Path('base.sha256').read_text().splitlines():
    digest, name = line.split()
    if name.startswith('inputs/modules/'):
        with gzip.open(src / 'modules' / (Path(name).name + '.gz')) as f:
            assert hashlib.file_digest(f, 'sha256').hexdigest() == digest
print(f'Armada layout OK: {len(objects)} unique upstream objects, {len(entries)} entries')
