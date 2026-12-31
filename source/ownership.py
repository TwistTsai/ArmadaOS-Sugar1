"""Record uid/gid and special modes before leaving the rootless build namespace."""
import json
import os
from pathlib import Path
import shutil
import stat
import sys

base = Path(sys.argv[1])
tree = base / 'deployment'
shutil.rmtree(base / 'rootfs')
meta = {}
special = {}
for directory, dirs, files in os.walk(tree):
    for name in dirs + files:
        path = Path(directory) / name
        info = path.lstat()
        if info.st_uid or info.st_gid:
            meta[str(path.relative_to(tree))] = [info.st_uid, info.st_gid]
        if (info.st_mode & (stat.S_ISUID | stat.S_ISGID)
                or (stat.S_ISREG(info.st_mode) and not info.st_mode & stat.S_IRUSR)
                or (stat.S_ISDIR(info.st_mode) and info.st_mode & 0o700 != 0o700)):
            special[str(path)] = oct(stat.S_IMODE(info.st_mode))
for name in meta:
    os.lchown(tree / name, 0, 0)
# Host-side mkfs must be able to read even mode-000 shadow files.
# The mkfs user namespace restores the original modes in both filesystem images.
for name, mode in special.items():
    os.chmod(name, int(mode, 8) | (0o700 if os.path.isdir(name) else 0o400))
(base / 'deployment-owners.json').write_text(json.dumps(meta))
(base / 'oci-ownership.json').write_text('{}')
(tree / 'special-modes.json').write_text(json.dumps(special))
