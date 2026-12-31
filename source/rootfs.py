"""Use the upstream arm64 package graph with locally compiled Decky bundles."""
from pathlib import Path
import argparse
import os
import platform
import subprocess as sp
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument('--check', action='store_true')
check = parser.parse_args().check
src = Path(__file__).resolve().parents[1] / '.work/src'
os.chdir(src)
plugins = ['armada-control', 'armada-store', 'armada-emulation']
recipe = Path('Containerfile').read_text()
start = recipe.index('FROM docker.io/library/node:')
end = recipe.index('FROM scratch AS ctx', start)
recipe = recipe[:start] + 'FROM scratch AS decky-build\n' + ''.join(
    f'COPY native-dist/{p}/ /build/{p}/dist/\n' for p in plugins
) + recipe[end:]
lint = 'RUN bootc container lint'
if recipe.count(lint) != 1:
    raise ValueError('Unexpected upstream bootc check')
args = ['podman', 'build', '--network=host', '--platform', 'linux/arm64',
        '--pull=missing', '--target', 'armada-rootfs', '-t', 'localhost/armada-sugar1:dev']
base = os.getenv('FEDORA_BOOTC', (src.parents[1] / 'source/fedora.lock').read_text().strip())
cross = platform.machine() == 'x86_64'
if cross:
    base = 'localhost/sugar1-native-base:45'
    # QEMU user mode in Ubuntu 24.04 lacks openat2. Keep other lint failures fatal.
    recipe = recipe.replace(lint, """RUN bootc container lint >/tmp/bootc-lint 2>&1 || { cat /tmp/bootc-lint >&2; grep -Fxq 'error: Linting: Function not implemented (os error 38)' /tmp/bootc-lint || exit 1; echo 'QEMU lacks openat2, bootc lint incomplete' >&2; }; cat /tmp/bootc-lint; rm /tmp/bootc-lint""")
args.extend(['--build-arg', f'BASE_IMAGE={base}'])
lockfile = src.parents[1] / 'source/components.lock'
manifests = dict(line.split() for line in lockfile.with_name("containers.lock").read_text().splitlines())
locked = dict(row.split() for row in lockfile.read_text().splitlines())
refs = {line.split()[1] for line in recipe.splitlines()
        if line.startswith('ARG ') and line.endswith('_REF')}
count = len(refs)
for script in sorted(Path('packages').glob('*/build.sh')):
    package = script.parent.name
    if (script.parent / 'RELEASE.env').exists():
        continue
    key = package.upper().replace('-', '_') + '_REF'
    refs.remove(key)
    digest = sp.check_output(['packages/package-hash.sh', package], text=True).strip()
    if locked.pop(package) != digest:
        raise ValueError(f'Component source changed: {package} ({digest})')
    if package == 'kernel':
        ref = f'localhost/armada/pkg/kernel:{digest}'
    else:
        repo = f'ghcr.io/armada-os/armada/pkg/{package}'
        ref = repo + '@' + manifests[repo + ':' + digest]
    args.extend(['--build-arg', f'{key}={ref}'])
if locked or refs:
    raise ValueError('Package graph mismatch')
if check:
    for plugin in plugins:
        if not (Path('decky') / plugin / 'dist/index.js').is_file():
            raise ValueError(f'Missing bundle for {plugin}')
    print(f'Checked {count} component hashes and {len(plugins)} plugin bundles')
    raise SystemExit(0)
version = "20261229.c8e8a36"
with tempfile.TemporaryDirectory(dir=src.parent) as tmp:
    ctx = Path(tmp)
    (ctx / 'Containerfile').write_text(recipe)
    for name in ('system_files', 'build_files', 'decky'):
        sp.run(['cp', '-a', '--reflink=auto', name, ctx], check=True)
    if cross:
        script = ctx / 'build_files/build.sh'
        script.write_text(script.read_text().replace('run_step ./10-base-packages.sh\n', ''))
        for name in ('20-install-kernel.sh', '30-install-steam-session.sh'):
            step = script.parent / name
            lines = step.read_text().splitlines()
            for i, line in enumerate(lines):
                if line.startswith('tar '):
                    archive, dest = line.split()[-3::2]
                    lines[i] = (f"zstd -dc {archive} | python3 -c 'import tarfile,sys; "
                                f'tarfile.open(fileobj=sys.stdin.buffer, mode="r|").extractall(sys.argv[1], filter="fully_trusted")'
                                f"' {dest}")
            step.write_text('\n'.join(lines) + '\n')
    for plugin in plugins:
        dist = ctx / 'native-dist' / plugin
        dist.mkdir(parents=True)
        sp.run(['cp', '-a', f'decky/{plugin}/dist/.', dist], check=True)
    (ctx / '.containerignore').write_text(Path('.dockerignore').read_text())
    sp.run(args + ['--build-arg', f'ARMADA_VERSION={version}', str(ctx)], check=True)
