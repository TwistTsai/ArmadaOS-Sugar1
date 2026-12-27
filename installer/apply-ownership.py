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

    extra_user_paths = [
        var_root / "home/armada",
        var_root / "home/armada/sugar1-tests",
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

    run_chown_batches(groups)

    restored = 0
    if special_modes_path and special_modes_path.exists():
        special = json.loads(special_modes_path.read_text(encoding="utf-8"))
        for path, mode in special.items():
            mode_text = str(mode)
            if mode_text.startswith("0o"):
                mode_text = mode_text[2:]
            subprocess.run(["chmod", mode_text, "--", path], check=True)
            restored += 1

    print(f"applied={total} missing={missing} restored_modes={restored}")


if __name__ == "__main__":
    main()
