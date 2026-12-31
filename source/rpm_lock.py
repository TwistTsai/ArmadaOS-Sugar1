"""Constrain DNF transactions and check the final ARM64 package inventory."""
from pathlib import Path
import difflib
import subprocess
import sys

source = Path(__file__).resolve().parent
expected = (source / 'system-rpm.lock').read_text().splitlines()


def write_lock(path):
    with path.open('w') as out:
        print('version = "1.0"', file=out)
        for line in expected + (source / 'base-extra.lock').read_text().splitlines():
            name, evr, arch = line.split()
            if arch not in ('aarch64', 'noarch'):
                raise ValueError(line)
            print(f'[[packages]]\nname = "{name}"\n[[packages.conditions]]\n'
                  f'key = "evr"\ncomparator = "="\nvalue = "{evr}"', file=out)


def verify():
    result = subprocess.check_output([
        'podman', 'run', '--rm', '--network', 'none', '--pull=never',
        '--arch', 'arm64', '--entrypoint', 'rpm', 'localhost/armada-sugar1:dev',
        '-qa', '--qf', '%{NAME} %{EVR} %{ARCH}\\n'], text=True)
    actual = sorted(line for line in result.splitlines() if not line.startswith('gpg-pubkey '))
    if actual != expected:
        print(*difflib.unified_diff(expected, actual, 'system-rpm.lock', 'built', lineterm=''),
              sep='\n', file=sys.stderr)
        raise SystemExit('RPM versions differ from the tested build')
    print(f'Verified {len(actual)} installed RPM versions')


if __name__ == '__main__':
    verify()
