"""Materialize the pinned Sugar 1 OSTree layout from Armada OCI + device deltas."""
import collections
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile

from fetch import layers

SOURCE = Path('upstream')
DEST = Path('.work/native-inputs').resolve()
BASE = DEST / 'base'
ROOT = BASE / 'r5b-full'


def compose():
    with gzip.open(SOURCE / 'layout.json.gz') as stream:
        entries, attrs, groups = json.load(stream)
    ROOT.mkdir(parents=True)
    for i in (1, 2, 3):
        (ROOT / f"p{i}-root").mkdir()
    files = collections.defaultdict(list)
    for name, entry in entries.items():
        path = ROOT / name
        if not path.is_relative_to(ROOT) or '..' in path.parts:
            raise ValueError(name)
        if entry[0] == 'd':
            path.mkdir(exist_ok=True)
        elif entry[0] == 'f':
            files[entry[2]].append(name)

    def store(digest, data):
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f'Invalid payload for {digest}')
        for name in files.pop(digest):
            with (ROOT / name).open('xb') as output:
                output.write(data)

    for group, hashes in groups.items():
        with subprocess.Popen([DEST / 'tools/zstd-root/usr/bin/zstd', '-dc',
                               SOURCE / (group + '.delta')], stdout=subprocess.PIPE) as proc:
            for digest in hashes:
                size = entries[files[digest][0]][3]
                store(digest, proc.stdout.read(size))
            if proc.stdout.read(1) or proc.wait():
                raise ValueError(group)

    # Only use bytes from regular OCI members. Names, whiteouts and links are
    # governed exclusively by the deployment manifest, never by tar extraction.
    for layer in layers():
        with tarfile.open(layer, 'r|gz', bufsize=1024*1024) as archive:
            for member in archive:
                if member.isfile():
                    data = archive.extractfile(member).read()
                    digest = hashlib.sha256(data).hexdigest()
                    if digest in files:
                        store(digest, data)
    if files:
        raise ValueError(f'{len(files)} missing objects, first: {next(iter(files.values()))}')
    for name, entry in entries.items():
        if entry[0] == 'h':
            os.link(ROOT / entry[1], ROOT / name)
        elif entry[0] == 's':
            os.symlink(entry[1], ROOT / name)
    for name, fields in attrs.items():
        if name in entries:
            for key, value in fields.items():
                if key.startswith('user.'):
                    os.setxattr(ROOT / name, key, bytes.fromhex(value), follow_symlinks=False)
    for name, entry in reversed(entries.items()):
        if entry[0] in ('f', 'd'):
            os.chmod(ROOT / name, entry[1])
    for name in ('OSTREE_COMMIT', 'OSTREE_BOOTSUM'):
        shutil.copyfile(SOURCE / name, BASE / name)
    with gzip.open(SOURCE / 'ownership.json.gz') as src:
        (BASE / 'oci-ownership.json').write_bytes(src.read())
    modes = json.loads((SOURCE / 'modes.json').read_text())
    (ROOT / 'special-modes.json').write_text(json.dumps({str(ROOT / k): v for k, v in modes.items()}))
    (DEST / 'modules').mkdir()
    for path in (SOURCE / 'modules').glob('*.ko.gz'):
        with gzip.open(path) as src:
            (DEST / 'modules' / path.stem).write_bytes(src.read())


if __name__ == '__main__':
    compose()
