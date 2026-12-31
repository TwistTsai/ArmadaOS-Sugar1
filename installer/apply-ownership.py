#!/usr/bin/env python3
import json
import os
import pathlib
import subprocess
import sys


def run_chown_batches(groups):
    for (uid, gid), paths in groups.items():
        spec = f"{uid}:{gid}"
        for start in range(0, len(paths), 400):
            batch = paths[start:start + 400]
            subprocess.run(["chown", "-h", spec, "--", *batch], check=True)


def main():
    p3_root = pathlib.Path(sys.argv[1])
    commit = sys.argv[2]
    ownership_path = pathlib.Path(sys.argv[3])
    special_modes_path = pathlib.Path(sys.argv[4]) if len(sys.argv) > 4 else None
    deploy = p3_root / "ostree/deploy/default/deploy" / f"{commit}.0"
    var_root = p3_root / "ostree/deploy/default/var"

    ownership = json.loads(ownership_path.read_text(encoding="utf-8"))
    groups = {}
    missing = 0
    total = 0

    for rel, pair in ownership.items():
        uid, gid = int(pair[0]), int(pair[1])
        targets = []
        if rel.startswith("var/"):
            targets.append(var_root / rel[len("var/"):])
        elif rel.startswith("etc/"):
            sub = rel[len("etc/"):]
            targets.append(deploy / "etc" / sub)
            targets.append(deploy / "usr/etc" / sub)
        elif rel.startswith("usr/"):
            targets.append(deploy / rel)
        elif rel.startswith("run/"):
            continue
        else:
            continue

        for target in targets:
            if not target.exists() and not target.is_symlink():
                missing += 1
                continue
            groups.setdefault((uid, gid), []).append(str(target))
            total += 1

    source_owners = ownership_path.resolve().with_name("deployment-owners.json")
    if source_owners.exists():
        for rel, ids in json.loads(source_owners.read_text()).items():
            path = pathlib.Path(rel)
            if path.parts[0] != "p3-root" or ".." in path.parts:
                raise ValueError(rel)
            target = p3_root.joinpath(*path.parts[1:])
            if target.exists() or target.is_symlink():
                groups.setdefault(tuple(ids), []).append(str(target))
                total += 1
            else:
                missing += 1

    extra_user_paths = [
        var_root / "home/armada",
        var_root / "home/armada/.config/steamos-manager",
    ]
    for base in extra_user_paths:
        if not base.exists():
            continue
        groups.setdefault((1000, 1000), []).append(str(base))
        total += 1
        for root, dirs, files in os.walk(base):
            for name in dirs + files:
                path = pathlib.Path(root) / name
                groups.setdefault((1000, 1000), []).append(str(path))
                total += 1

    if os.getuid() != 0 or not os.environ.get("_CONTAINERS_USERNS_CONFIGURED"):
        raise RuntimeError("Run in the rootless Podman build namespace")
    special = json.loads(special_modes_path.read_text()) if special_modes_path.exists() else {}
    original_modes = {path: os.stat(path).st_mode & 0o7777 for path in special}
    owners = {}
    for paths in groups.values():
        for path in paths:
            info = os.lstat(path)
            owners.setdefault((info.st_uid, info.st_gid), []).append(path)
    try:
        run_chown_batches(groups)
        for path, mode in special.items():
            os.chmod(path, int(str(mode), 8))
        print(f"applied={total} missing={missing} restored_modes={len(special)}", flush=True)
        subprocess.run(sys.argv[5:], check=True)
    finally:
        # The installer builds two filesystems from the same staging tree.
        run_chown_batches(owners)
        for path, mode in original_modes.items():
            os.chmod(path, mode)


if __name__ == "__main__":
    main()
