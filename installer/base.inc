#!/usr/bin/python3
"""Install the running Armada image alongside Android on internal storage."""

import argparse
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
import fcntl
import hashlib
import html
import json
import os
from pathlib import Path
import platform
import re
import select
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import tomllib

MIB = 1024**2
GIB = 1024**3
ESP_SIZE, BOOT_SIZE, ROOT_MIN, ANDROID_MIN = 512 * MIB, GIB, 32 * GIB, 8 * GIB
RESERVE = ESP_SIZE + BOOT_SIZE + ROOT_MIN + 64 * MIB
ESP_TYPE = "c12a7328-f81f-11d2-ba4b-00a0c93ec93b"
LINUX_TYPE = "0fc63daf-8483-4772-8e79-3d69d8477de4"
BTRFS_OPTS = "noatime,compress=zstd:1,discard=async"
SELF = "/usr/libexec/armada/armada-installer"
BOOTIMG = "/usr/libexec/armada/armada-bootimg-update"
ICON = "armada-installer"
EFIUPDATE = "/usr/libexec/armada/armada-efi-update"
RECOVERY = ("To retry from SD, select SD as the boot source in ABL and re-run the installer. "
            "To abandon the internal installation, select UNINSTALL CFW in ABL.")


class Error(Exception):
    pass


class Cancelled(Exception):
    pass


class Interrupted(Error):
    def __init__(self, signum):
        self.signum = signum
        super().__init__(f"operation interrupted by signal {signum}")


def run(*args, capture=False, check=True, input=None, **kwargs):
    args = [str(arg) for arg in args]
    kwargs.setdefault("stdout", subprocess.PIPE if capture else None)
    kwargs.setdefault("stderr", subprocess.PIPE if capture else None)
    if input is not None:
        kwargs["stdin"] = subprocess.PIPE
    child = subprocess.Popen(args, text=True, **kwargs)
    previous, interrupted = {}, []

    def forward(signum, _frame):
        interrupted.append(signum)
        child.send_signal(signum)

    try:
        for signum in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
            previous[signum] = signal.signal(signum, forward)
        out, err = child.communicate(input)
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)
    if interrupted:
        raise Interrupted(interrupted[0])
    if check and child.returncode:
        raise Error(f"{shlex.join(args)} failed ({child.returncode})" + (f": {err.strip()}" if err else ""))
    return subprocess.CompletedProcess(args, child.returncode, out, err)


def output(*args):
    return run(*args, capture=True).stdout.strip()


def ostree_api():
    import gi
    gi.require_version("OSTree", "1.0")
    from gi.repository import Gio, OSTree
    return Gio, OSTree


def repo_path(repo):
    # Libostree may return a /proc/self/fd path that child processes cannot use.
    return str(Path(repo.get_path().get_path()).resolve(strict=True))


def part_node(device, number):
    return f"{device}{'p' if device[-1].isdigit() else ''}{number}"


@dataclass(frozen=True)
class Partition:
    number: int
    start: int
    end: int
    name: str
    type: str
    uuid: str = ""
    attrs: str = ""


@dataclass(frozen=True)
class Table:
    device: str
    sector_size: int
    first: int
    last: int
    disk_id: str
    parts: tuple
    entry_count: int = 128
    unused: tuple = ()

    @classmethod
    def parse(cls, device, data):
        try:
            t = data["partitiontable"]
            sector = t["sectorsize"]
            if (t["label"] != "gpt" or t["unit"] != "sectors" or t["device"] != device
                    or type(sector) is not int or sector not in (512, 4096)):
                raise ValueError("expected a GPT disk with 512 or 4096 byte sectors")
            first, last = t["firstlba"], t["lastlba"]
            if type(first) is not int or type(last) is not int or not 0 < first < last:
                raise ValueError("invalid usable disk bounds")
            count = t.get("table-length", 128)
            if not re.fullmatch(r"[1-9][0-9]*", str(count)) or int(count) > 2**32 - 1:
                raise ValueError("invalid GPT entry count")
            count = int(count)
            parts, unused = [], []
            for p in t["partitions"]:
                node = p["node"]
                match = re.fullmatch(re.escape(device) + ("p" if device[-1].isdigit() else "") + r"([1-9][0-9]*)", node)
                if not match or int(match[1]) > count:
                    raise ValueError("invalid partition number")
                if p["type"] == "00000000-0000-0000-0000-000000000000":
                    unused.append(int(match[1]))
                    continue
                if type(p["start"]) is not int or type(p["size"]) is not int or p["size"] <= 0:
                    raise ValueError("invalid partition extent or device node")
                if not isinstance(p.get("name", ""), str):
                    raise ValueError("invalid partition name")
                parts.append(Partition(int(match[1]), p["start"], p["start"] + p["size"],
                                       p.get("name", ""), p["type"].lower(), p["uuid"].lower(), p.get("attrs", "")))
            ordered = sorted(parts, key=lambda p: p.start)
            if (len({p.number for p in parts} | set(unused)) != len(parts) + len(unused)
                    or any(p.start < first or p.end > last + 1 for p in parts)
                    or any(a.end > b.start for a, b in zip(ordered, ordered[1:]))):
                raise ValueError("overlapping or out-of-bounds partitions")
            return cls(device, sector, first, last, t["id"].lower(), tuple(sorted(parts, key=lambda p: p.number)), count, tuple(sorted(unused)))
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            raise Error(f"Could not validate the partition table: {error}") from error

    def layout(self):
        userdata = [p for p in self.parts if p.name == "userdata"]
        if len(userdata) != 1:
            raise Error("Expected exactly one Android userdata partition")
        userdata = userdata[0]
        tail = tuple(sorted((p for p in self.parts if p.start >= userdata.end), key=lambda p: p.start))
        return userdata, tail

    def info(self):
        userdata, tail = self.layout()
        android_gib = (userdata.end - userdata.start) * self.sector_size // GIB
        if tail:
            return dict(mode="occupied", partition_names=", ".join(
                            f"{part_node(self.device, p.number)} ({p.name or 'unnamed'})" for p in tail),
                        android_gib=android_gib, linux_gib=sum(p.end - p.start for p in tail) * self.sector_size // GIB)
        maximum = ((userdata.end * self.sector_size // MIB * MIB)
                   - align_up(userdata.start * self.sector_size) - RESERVE) // GIB
        if maximum < ANDROID_MIN // GIB:
            return dict(mode="toosmall", needed_gib=RESERVE // GIB, android_current_gib=android_gib)
        return dict(mode="fresh", android_min_gib=ANDROID_MIN // GIB, android_max_gib=maximum,
                    android_current_gib=android_gib)


def align_up(value):
    return (value + MIB - 1) // MIB * MIB


def read_table(device):
    try:
        return Table.parse(device, json.loads(output("sfdisk", "--json", device)))
    except ValueError as error:
        raise Error(f"Invalid partition table output: {error}") from error


def table_fingerprint(table):
    ident = os.stat(table.device).st_rdev
    diskseq = (Path("/sys/dev/block") / f"{os.major(ident)}:{os.minor(ident)}" / "diskseq").read_text().strip()
    data = dict(table=asdict(table), device_id=ident, disk_sequence=diskseq)
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class Plan:
    table: Table
    operation: str
    userdata: Partition
    userdata_end: int
    remove: tuple
    create: tuple

    @classmethod
    def make(cls, table, userdata_gib=None):
        userdata, tail = table.layout()
        sector = table.sector_size
        end = max(p.end for p in (userdata, *tail))
        if tail:
            if userdata_gib is not None:
                raise Error("--userdata-gib only applies to a fresh install")
            operation, ud_end = "replace", userdata.end
            start = align_up(ud_end * sector) // sector
        else:
            info = table.info()
            if info["mode"] == "toosmall":
                raise Error("Not enough space for Android and Armada")
            if type(userdata_gib) is not int or not info["android_min_gib"] <= userdata_gib <= info["android_max_gib"]:
                raise Error(f"Android size must be {info['android_min_gib']}..{info['android_max_gib']} GiB")
            operation = "fresh"
            ud_end = (align_up(userdata.start * sector) + userdata_gib * GIB) // sector
            start = ud_end
        end = end * sector // MIB * MIB // sector
        if (end - start) * sector < ESP_SIZE + BOOT_SIZE + ROOT_MIN:
            raise Error("Space after userdata is too small; use UNINSTALL CFW in ABL, then install with a smaller Android size")
        used = {p.number for p in table.parts if p not in tail}
        preferred = [userdata.number + offset for offset in (1, 2, 3)]
        free = [number for number in range(1, table.entry_count + 1) if number not in used]
        numbers = preferred if all(number in free for number in preferred) else free[:3]
        if len(numbers) != 3:
            raise Error("Not enough free GPT partition slots")
        esp_end, boot_end = start + ESP_SIZE // sector, start + (ESP_SIZE + BOOT_SIZE) // sector
        create = (Partition(numbers[0], start, esp_end, "ARMADA", ESP_TYPE),
                  Partition(numbers[1], esp_end, boot_end, "ARMADA_BOOT", LINUX_TYPE),
                  Partition(numbers[2], boot_end, end, "ARMADA_ROOT", LINUX_TYPE))
        return cls(table, operation, userdata, ud_end, tail, create)

    def describe(self):
        if self.operation == "replace":
            names = ", ".join(f"{part_node(self.table.device, p.number)} ({p.name or 'unnamed'})" for p in self.remove)
            return f"Erase ALL partitions after Android userdata on {self.table.device} ({names}) and install the running Armada image? All data in these partitions will be lost. Userdata and earlier partitions stay unchanged."
        size = (self.userdata_end - self.userdata.start) * self.table.sector_size // GIB
        return f"Install the running Armada image and resize Android to {size} GiB? All Android user data will be erased."

    def script(self):
        if self.operation == "reinstall":
            raise Error("Reinstall must not rewrite the GPT")
        table = self.table
        lines = ["label: gpt", f"label-id: {table.disk_id}", "unit: sectors",
                 f"first-lba: {table.first}", f"last-lba: {table.last}",
                 f"sector-size: {table.sector_size}", f"table-length: {table.entry_count}"]
        parts = [replace(p, end=self.userdata_end) if p == self.userdata else p
                 for p in table.parts if p not in self.remove] + list(self.create)
        for p in sorted(parts, key=lambda p: p.number):
            name = re.sub(r'["\\\x00-\x1f]', lambda m: f"\\x{ord(m[0]):02x}", p.name)
            fields = [f"start={p.start}", f"size={p.end - p.start}", f"type={p.type}",
                      f'name="{name}"']
            if p.uuid:
                fields.append("uuid=" + p.uuid)
            if p.attrs:
                fields.append("attrs=" + json.dumps(p.attrs))
            lines.append(part_node(table.device, p.number) + ": " + ", ".join(fields))
        return "\n".join(lines) + "\n"

    def write(self):
        run("sfdisk", "--no-reread", "--no-tell-kernel", "--wipe=never", "--wipe-partitions=never",
            self.table.device, input=self.script())

    def verify(self, actual):
        expected = {p.number: p for p in self.table.parts if p not in self.remove}
        expected[self.userdata.number] = replace(self.userdata, end=self.userdata_end)
        new = {p.number: p for p in self.create}
        if ((actual.device, actual.sector_size, actual.first, actual.last, actual.disk_id, actual.entry_count)
                != (self.table.device, self.table.sector_size, self.table.first, self.table.last, self.table.disk_id, self.table.entry_count)
                or actual.unused or {p.number for p in actual.parts} != expected.keys() | new.keys()):
            raise Error("Partition table does not match the installation plan")
        for p in actual.parts:
            wanted = new.get(p.number)
            if (wanted and replace(p, uuid="", attrs="") != wanted) or (not wanted and p != expected[p.number]):
                raise Error(f"Partition {p.number} does not match the installation plan")


    def verify_kernel(self):
        for p in (replace(self.userdata, end=self.userdata_end), *self.create):
            node = part_node(self.table.device, p.number)
            path = Path("/sys/class/block") / Path(self.table.device).name / Path(node).name
            try:
                ident = os.stat(node).st_rdev
                device_id = (path / "dev").read_text().strip()
                # Sysfs uses 512-byte sectors even on 4Kn disks.
                start = int((path / "start").read_text()) * 512
                size = int((path / "size").read_text()) * 512
            except (OSError, ValueError) as error:
                raise Error(f"Could not verify the kernel partition mapping for {node}: {error}") from error
            if (device_id != f"{os.major(ident)}:{os.minor(ident)}"
                    or start != p.start * self.table.sector_size
                    or size != (p.end - p.start) * self.table.sector_size):
                raise Error(f"Kernel partition mapping for {node} does not match the installation plan")


def discover_device(override=None):
    if override:
        device = str(Path(override).resolve(strict=True))
    else:
        disks = json.loads(output("lsblk", "--json", "--paths", "--output", "NAME,TYPE,PARTLABEL"))["blockdevices"]
        candidates = [d["name"] for d in disks if d["type"] == "disk"
                      and any(p.get("partlabel") == "userdata" for p in d.get("children", []))]
        if len(candidates) != 1:
            raise Error("Could not uniquely identify internal storage; use --device or ARMADA_INTERNAL_DEVICE")
        device = candidates[0]
    if not Path(device).is_block_device() or output("lsblk", "-dnro", "TYPE", device) != "disk":
        raise Error(f"{device} is not a whole block device")
    return device


def refuse_boot_disk(device):
    mount = "/sysroot" if Path("/sysroot").is_mount() else "/"
    source = output("findmnt", "--noheadings", "--output", "SOURCE", "--target", mount).split("[", 1)[0]
    if not Path(source).is_block_device():
        raise Error("Cannot determine the boot disk; refusing to modify internal storage")
    ancestors = output("lsblk", "--inverse", "--noheadings", "--raw", "--output", "MAJ:MIN", source).splitlines()
    ident = os.stat(device).st_rdev
    if not ancestors or f"{os.major(ident)}:{os.minor(ident)}" in ancestors:
        raise Error("Refusing to modify the disk the running system booted from")


def require_idle(plan):
    parts = list(plan.remove)
    if plan.operation != "replace":
        parts.append(plan.userdata)
    mounted = {line.split()[2] for path in ("/proc/1/mountinfo", "/proc/self/mountinfo")
               for line in Path(path).read_text().splitlines()}
    swaps = {os.stat(line.split()[0]).st_rdev for line in Path("/proc/swaps").read_text().splitlines()[1:]}
    for p in parts:
        node = part_node(plan.table.device, p.number)
        ident = os.stat(node).st_rdev
        key = f"{os.major(ident)}:{os.minor(ident)}"
        if key in mounted or ident in swaps or any((Path("/sys/dev/block") / key / "holders").iterdir()):
            raise Error(f"{node} is in use; unmount it and disable its swap or device mappings before continuing")


@contextmanager
def inhibit_sleep():
    # Starting systemd-inhibit does not mean logind has granted the lock.
    child = subprocess.Popen(["systemd-inhibit", "--what=sleep:idle:shutdown", "--who=Armada Installer",
                              "--why=installer operation in progress", "--mode=block", sys.executable, "-c",
                              "import time; print('ready', flush=True); time.sleep(2147483647)"],
                             stdout=subprocess.PIPE, start_new_session=True)
    try:
        if not select.select([child.stdout], [], [], 10)[0] or child.stdout.readline() != b"ready\n":
            raise Error("Could not inhibit sleep and shutdown; installation was not started")
        yield
    finally:
        if child.poll() is None:
            os.killpg(child.pid, signal.SIGTERM)
        child.wait()
        child.stdout.close()


