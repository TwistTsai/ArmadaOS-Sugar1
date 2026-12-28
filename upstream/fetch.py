"""Fetch the exact arm64 Armada OCI layers. Never extract archive paths."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

MANIFEST = '8bc1083e7a46f79049c8780e84ba35dabed301e45deae6b52a11823b84e5291d'
REPO = 'armada-os/armada'
CACHE = Path(os.environ.get('ARMADA_OCI', '.cache/oci')) / 'blobs/sha256'
CURL = ['curl', '--fail', '--silent', '--show-error', '--location', '--proto', '=https',
        '--connect-timeout', '30', '--speed-limit', '1024', '--speed-time', '90']


def checksum(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def fetch(digest, kind='blobs'):
    target = CACHE / digest
    if target.is_file():
        if checksum(target) != digest:
            raise ValueError(f'Corrupt cache file: {target}')
        return target
    tmp = target.with_suffix('.part')
    for attempt in range(5):
        try:
            token = json.loads(subprocess.check_output(CURL + [
                f'https://ghcr.io/token?scope=repository:{REPO}:pull&service=ghcr.io']))['token']
            cmd = CURL + ['-H', f'Authorization: Bearer {token}', '-H',
                          'Accept: application/vnd.oci.image.manifest.v1+json',
                          '-C', '-', '-o', str(tmp),
                          f'https://ghcr.io/v2/{REPO}/{kind}/sha256:{digest}']
            result = subprocess.run(cmd)
            if result.returncode in (33, 36):
                tmp.unlink(missing_ok=True)
            if tmp.exists() and (not result.returncode or result.returncode == 22):
                if checksum(tmp) == digest:
                    tmp.replace(target)
                    return target
                tmp.unlink()
        except (subprocess.CalledProcessError, ValueError, KeyError):
            pass
        time.sleep(2 ** attempt)
    raise RuntimeError(f'Failed to download {digest}, run make clean then make image to resume')


def layers():
    CACHE.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(fetch(MANIFEST, 'manifests').read_bytes())
    config = json.loads(fetch(manifest['config']['digest'][7:]).read_bytes())
    rev = Path('hardware/UPSTREAM').read_text().strip()
    if config['architecture'] != 'arm64' or config['config']['Labels']['org.opencontainers.image.revision'] != rev:
        raise ValueError('Armada revision or architecture mismatch')
    ids = list(dict.fromkeys(layer['digest'][7:] for layer in manifest['layers']))
    with concurrent.futures.ThreadPoolExecutor(4) as workers:
        for n, path in enumerate(workers.map(fetch, ids), 1):
            print(f'Armada layer {n}/{len(ids)} verified', flush=True)
            yield path


if __name__ == '__main__':
    list(layers())
