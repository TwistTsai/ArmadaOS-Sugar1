"""Validate the public release without the private system input bundle."""
from pathlib import Path
import re

version=Path('VERSION').read_text().strip()
assert re.fullmatch(r'\d+\.\d+',version)
for name in ('build.sh','publish-local.sh','release.sh','installer/assemble.py','installer/verify.sh','docs/BUILD.md','docs/INSTALL.md'):
    assert f'armada-sugar1-{version}-ufs58-installer.img' in Path(name).read_text(),name
assert f'v{version} ' in Path('installer/tree/usr/lib/sugar1-r11/start').read_text()
hw=Path('hardware')
patches=sorted((hw/'files/packages/kernel/patches').glob('*.patch'))
assert [p.name[:4] for p in patches]==list(map(str,range(1319,1330)))
diff=(hw/'integration.patch').read_text()
for p in patches:
    assert '+'+p.name in diff and '--- ' in p.read_text()
assert (hw/'files/packages/kernel/dts/sm8650-onexsugar-sugar1.dts').is_file()
assert re.fullmatch('[0-9a-f]{40}',(hw/'UPSTREAM').read_text().strip())
print('Version and hardware sources verified:',version)
