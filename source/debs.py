"""Cache the exact Debian cross compiler and Ubuntu image tools."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from pathlib import Path
import subprocess
import sys
import tempfile

source = Path(__file__).resolve().parent
mode, = sys.argv[1:]
if mode == 'cross-downloads':
    cache = source.parent / '.cache/cross-debs'
    mirrors = ('https://deb.debian.org/debian/',
               'https://snapshot.debian.org/archive/debian/20261231T010000Z/')
elif mode == 'noble':
    cache = source.parent / '.cache/debs'
    mirrors = ('https://archive.ubuntu.com/ubuntu/',
               'https://snapshot.ubuntu.com/ubuntu/20261231T010000Z/')
else:
    raise ValueError(mode)
cache.mkdir(parents=True, exist_ok=True)


def valid(path, expected):
    if not path.is_file():
        return False
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest() == expected


def fetch(line):
    expected, path = line.split()
    target = cache / Path(path).name
    if valid(target, expected):
        return
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        partial = Path(tmp) / target.name
        for mirror in mirrors:
            result = subprocess.run(['curl', '--proto', '=https', '-fsSL', '--retry', '3',
                                     '--connect-timeout', '20', '--max-time', '600',
                                     '-o', partial, mirror + path])
            if result.returncode == 0 and valid(partial, expected):
                partial.replace(target)
                return
        raise RuntimeError('Download or checksum failed for ' + path)


entries = (source / f'{mode}.lock').read_text().splitlines()
with ThreadPoolExecutor(max_workers=6) as pool:
    for i, _ in enumerate(pool.map(fetch, entries), 1):
        if i % 25 == 0 or i == len(entries):
            print(f'Verified {mode} packages {i}/{len(entries)}', flush=True)
