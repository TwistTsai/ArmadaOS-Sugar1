"""Resolve the public Armada packages by digest and verify their OCI manifests."""
import concurrent.futures
import os
from pathlib import Path
import subprocess
import time

root = Path(__file__).resolve().parent
registry = 'ghcr.io/armada-os/armada/pkg/'
packages = dict(line.split() for line in (root / 'containers.lock').read_text().splitlines())
expected = {registry + package + ':' + tag for package, tag in
            (line.split() for line in (root / 'components.lock').read_text().splitlines())
            if package != 'kernel'}
if expected != packages.keys():
    raise ValueError('Component list and registry lock disagree')


fedora = (root / 'fedora.lock').read_text().strip()
if not os.getenv('FEDORA_BOOTC'):
    packages[fedora] = fedora.split('@')[1]


def fetch(tag):
    ref = tag if '@' in tag else tag.rsplit(':', 1)[0] + '@' + packages[tag]
    for attempt in range(3):
        if not subprocess.run(["podman", "image", "exists", ref]).returncode:
            break
        result = subprocess.run(['podman', 'pull', '--quiet', '--arch', 'arm64',
                                 ref], stdout=subprocess.DEVNULL)
        if result.returncode == 0:
            break
        if attempt == 2:
            raise RuntimeError('Cannot download ' + ref)
        time.sleep(5 * (attempt + 1))
    digest = subprocess.check_output(['podman', 'image', 'inspect', '--format',
                                      '{{.Digest}}', ref], text=True).strip()
    if packages[tag] != digest:
        raise ValueError('Manifest mismatch for ' + ref)
    print('Verified', ref, flush=True)


with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    list(pool.map(fetch, sorted(packages)))
