"""Use the upstream arm64 package graph with locally compiled Decky bundles."""
from pathlib import Path
import os
import subprocess as sp
import tempfile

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
base = os.getenv('FEDORA_BOOTC', 'quay.io/fedora/fedora-bootc:45')
args.extend(['--build-arg', f'BASE_IMAGE={base}'])
lockfile = Path(__file__).with_name('components.lock')
locked = dict(row.split() for row in lockfile.read_text().splitlines())
for script in sorted(Path('packages').glob('*/build.sh')):
    package = script.parent.name
    if (script.parent / 'RELEASE.env').exists():
        continue
    key = package.upper().replace('-', '_') + '_REF'
    if f'ARG {key}\n' not in recipe:
        raise ValueError(package)
    digest = sp.check_output(['packages/package-hash.sh', package], text=True).strip()
    if locked.pop(package) != digest:
        raise ValueError(f'Component source changed: {package} ({digest})')
    ref = f'localhost/armada/pkg/{package}:{digest}'
    if sp.run(['podman', 'image', 'exists', ref]).returncode:
        if package == 'kernel':
            raise ValueError('Local kernel package missing')
        ref = f'ghcr.io/armada-os/armada/pkg/{package}:{digest}'
    args.extend(['--build-arg', f'{key}={ref}'])
if locked or len([line for line in recipe.splitlines() if line.startswith("ARG ") and line.endswith("_REF")]) != args.count("--build-arg") - 1:
    raise ValueError('Package graph mismatch')
version = "20261229.c8e8a36"
with tempfile.TemporaryDirectory(dir=src.parent) as tmp:
    ctx = Path(tmp)
    (ctx / 'Containerfile').write_text(recipe)
    for name in ('system_files', 'build_files', 'decky'):
        sp.run(['cp', '-a', '--reflink=auto', name, ctx], check=True)
    for plugin in plugins:
        dist = ctx / 'native-dist' / plugin
        dist.mkdir(parents=True)
        sp.run(['cp', '-a', f'decky/{plugin}/dist/.', dist], check=True)
    (ctx / '.containerignore').write_text(Path('.dockerignore').read_text())
    sp.run(args + ['--build-arg', f'ARMADA_VERSION={version}', str(ctx)], check=True)
