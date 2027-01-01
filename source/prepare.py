"""Prepare a pinned upstream checkout without touching the developer's clone."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from rpm_lock import write_lock

root = Path(__file__).resolve().parents[1]
port = root
source = root / 'source'
work = port / '.work'
work.mkdir(exist_ok=True)
rev = (source / 'UPSTREAM').read_text().strip()


def firmware(dst):
    zstd = shutil.which('zstd') or work / 'tools/zstd-root/usr/bin/zstd'
    with subprocess.Popen([zstd, '-dc', port / 'upstream/firmware.delta'], stdout=subprocess.PIPE) as proc:
        for digest, size, paths in json.loads((source / 'firmware.json').read_text()):
            data = proc.stdout.read(size)
            if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
                raise ValueError('Firmware checksum mismatch')
            for name in paths:
                path = dst / name
                if not path.resolve().is_relative_to(dst.resolve()):
                    raise ValueError(name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
        if proc.stdout.read(1) or proc.wait():
            raise ValueError('Invalid firmware archive')


def prepare(tree):
    def git(*args):
        subprocess.run(['git', *args], cwd=tree, check=True)

    shutil.copytree(root / f'ArmadaOS-{rev[:8]}', tree, dirs_exist_ok=True, symlinks=True)
    git('init', '-q')
    git('apply', str(source / 'device.diff'))
    ignore = shutil.ignore_patterns('__pycache__', '*.pyc', 'node_modules', 'dist', '.git')
    shutil.copytree(source / 'files', tree, dirs_exist_ok=True, ignore=ignore)
    plugin = tree / 'decky/armada-control'
    shutil.rmtree(plugin)
    shutil.copytree(work / 'control', plugin)
    files = tree / 'build_files'
    write_lock(files / 'versionlock.toml')
    with (files / '10-base-packages.sh').open('a') as f:
        f.write("\necho '3371dd250e61d9e1633630073fefda153cd4426f72f4afa0c3373ae2e8fea03a"
                "  /etc/flatpak/remotes.d/flathub.flatpakrepo' | sha256sum -c -\n")
    build = files / 'build.sh'
    marker = 'cd /ctx/build_files'
    build.write_text(build.read_text().replace(marker, marker + '''
test ! -e /etc/dnf/versionlock.toml
install -m0644 versionlock.toml /etc/dnf/versionlock.toml
''') + '\nrm -f /etc/dnf/versionlock.toml\n')
    loader = tree / 'build_files/45-install-decky-plugins.sh'
    script = loader.read_text()
    start = script.index('decky_releases=')
    end = script.index('systemctl enable armada-decky-sync.service', start)
    loader.write_text(script[:start] + (source / 'decky.sh').read_text() + script[end:])
    shutil.copy2(root / 'decky-loader-v3.3.1-ffd103b9/dist/plugin_loader-release.service',
                 tree / 'build_files')
    usr = tree / 'system_files/usr'
    for name in ('armada-control', 'armada-powerd', 'device-env'):
        shutil.copy2(port / 'runtime' / name, usr / 'libexec/armada' / name)
    for origin, folder in (
        ('runtime/onexsugar-sugar1.conf', 'lib/armada/devices'),
        ('audio/HiFi.conf', 'share/alsa/ucm2/Qualcomm/sm8650/Sugar1'),
    ):
        (usr / folder).mkdir(parents=True, exist_ok=True)
        shutil.copy2(port / origin, usr / folder)
    modules = tree / 'system_files/etc/armada'
    modules.mkdir(parents=True, exist_ok=True)
    for name in ('sugar1_controller.py', 'sugar1_hw.py', 'sugar1-gamepad.yaml.in'):
        shutil.copy2(port / 'overlay/etc/armada' / name, modules)
    firmware(usr / 'lib/firmware')
    # Keep dracut output compatible with the SD installer cpio extension.
    dracut = tree / 'build_files/55-generate-initramfs.sh'
    dracut.write_text(dracut.read_text().replace('--no-hostonly ', '--no-hostonly --no-early-microcode --zstd '))
    kernel = tree / 'packages/kernel'
    adsp = kernel / 'firmware/qcom/sm8650'
    adsp.mkdir(parents=True)
    for name in ('adsp.mbn', 'adsp_dtb.mbn'):
        shutil.copy2(usr / 'lib/firmware/qcom/sm8650' / name, adsp / name)
    for name in ('aoss/qcom_aoss.c', 'ipcc/qcom-ipcc.c'):
        shutil.copy2(port / 'drivers' / name, kernel)
    script = kernel / 'scripts/build-kernel.sh'
    marker = '# ---------- 4. Generate config'
    contents = script.read_text()
    if contents.count(marker) != 1:
        raise ValueError('Unexpected upstream kernel script')
    script.write_text(contents.replace(marker, '''cp "$REPO_ROOT/qcom_aoss.c" drivers/soc/qcom/
cp "$REPO_ROOT/qcom-ipcc.c" drivers/mailbox/
cp -a "$REPO_ROOT/firmware" sugar-firmware
''' + marker))
    with (kernel / 'config/armada-kernel.config.overrides').open('a') as f:
        f.write('\nCONFIG_EXTRA_FIRMWARE="qcom/sm8650/adsp.mbn qcom/sm8650/adsp_dtb.mbn"\n'
                'CONFIG_EXTRA_FIRMWARE_DIR="sugar-firmware"\nCONFIG_TYPEC_MUX_GPIO_SBU=y\n')


with tempfile.TemporaryDirectory(dir=work) as tmp:
    tree = Path(tmp) / 'src'
    tree.mkdir()
    prepare(tree)
    dest = work / 'src'
    if dest.exists():
        if not (dest / '.git').is_dir():
            raise ValueError(dest)
        dest.rename(Path(tmp) / 'old')
    tree.rename(dest)
print(f'Prepared {rev} in {dest}')
