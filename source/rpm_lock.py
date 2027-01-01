"""Constrain DNF transactions and check the final ARM64 package inventory."""
from pathlib import Path
import difflib
import subprocess
import sys

source = Path(__file__).resolve().parent
expected = (source / 'system-rpm.lock').read_text().splitlines()
required = {line.split()[0]: line.split()[1] for line in expected}


def write_lock(path):
    with path.open('w') as out:
        print('version = "1.0"', file=out)
        for line in expected + (source / 'base-extra.lock').read_text().splitlines():
            name, evr, arch = line.split()
            if arch not in ('aarch64', 'noarch'):
                raise ValueError(line)
            if evr == '*':
                continue
            print(f'[[packages]]\nname = "{name}"\n[[packages.conditions]]\n'
                  f'key = "evr"\ncomparator = "="\nvalue = "{evr}"', file=out)


def verify():
    result = subprocess.check_output([
        'podman', 'run', '--rm', '--network', 'none', '--pull=never',
        '--arch', 'arm64', '--entrypoint', 'rpm', 'localhost/armada-sugar1:dev',
        '-qa', '--qf', '%{NAME} %{EVR} %{ARCH}\\n'], text=True)
    inventory = sorted(line for line in result.splitlines() if not line.startswith('gpg-pubkey '))
    output = source.parent / '.work/system-rpm.txt'
    output.parent.mkdir(exist_ok=True)
    output.write_text(''.join(line + '\n' for line in inventory))
    print(f'Installed RPM inventory: {output}')
    check_inventory(inventory)


def check_inventory(inventory):
    actual = []
    for line in inventory:
        name, evr, arch = line.split()
        if arch not in ('aarch64', 'noarch'):
            raise SystemExit(f'Unexpected RPM architecture: {line}')
        if name not in required:
            continue
        if required[name] == '*':
            line = f'{name} * {arch}'
        actual.append(line)
    actual.sort()
    if actual != expected:
        print(*difflib.unified_diff(expected, actual, 'system-rpm.lock', 'built', lineterm=''),
              sep='\n', file=sys.stderr)
        raise SystemExit('Required RPMs differ from the port requirements')
    print(f'Checked {len(inventory)} RPM architectures and {len(expected)} required packages')


if __name__ == '__main__':
    verify()
