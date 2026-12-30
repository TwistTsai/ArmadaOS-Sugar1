import json
import re
import shlex
import subprocess
import time
from pathlib import Path

PROFILE = Path("/etc/inputplumber/devices.d/00-sugar1.yaml")
TEMPLATE = Path("/etc/armada/sugar1-gamepad.yaml.in")
CONFIG = Path("/etc/armada/controller.conf")
SERVICE = "org.shadowblip.InputPlumber"
IFACE = "org.shadowblip.Input.CompositeDevice"
NAME = "Sugar 1 Internal Gamepad"
TYPES = ("deck-uhid", "xbox-series", "xb360", "ds5")


def bus(method, *args):
    return subprocess.check_output(
        ["busctl", "--system", "--timeout=2", method, SERVICE, *args],
        text=True, timeout=3).strip()


def composite():
    # The target tree can change during enumeration just after SetTargetDevices.
    for attempt in range(4):
        try:
            tree = bus("tree")
            break
        except subprocess.CalledProcessError:
            if attempt == 3:
                raise
            time.sleep(.15)
    for path in re.findall(r"/org/shadowblip/InputPlumber/CompositeDevice\d+", tree):
        if shlex.split(bus("get-property", path, IFACE, "Name"))[1] == NAME:
            return path


def internal_pad(source):
    phys = Path("/sys/class/input") / Path(source).name / "device/phys"
    try:
        return phys.read_text().strip() == "usb-0001:01:00.0-1/input0"
    except OSError:
        return False


def wait_target(expected, timeout=6):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            path = composite()
            if not expected and not path:
                return
            if path and expected:
                sources = shlex.split(bus("get-property", path, IFACE, "SourceDevicePaths"))[2:]
                if not any(internal_pad(source) for source in sources):
                    time.sleep(.2)
                    continue
                targets = shlex.split(bus("get-property", path, IFACE, "TargetDevices"))[2:]
                for target in targets:
                    if "/gamepad" in target:
                        actual = bus("get-property", target, "org.shadowblip.Input.Target", "DeviceType")
                        if shlex.split(actual)[1] == expected:
                            return
        except subprocess.SubprocessError:
            pass
        time.sleep(.2)
    raise RuntimeError(f"Sugar 1 gamepad did not switch to {expected or 'native'}")


def selected():
    if PROFILE.exists():
        line = next(x for x in PROFILE.read_text().splitlines() if x.startswith("target_devices:"))
        return json.loads(line.split(":", 1)[1])[0]
    if CONFIG.exists():
        value = CONFIG.read_text().strip().removeprefix("controller_type=")
        if value in TYPES:
            return value
    return TYPES[0]


def write(path, content):
    if content is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(content)
    tmp.replace(path)


def restart():
    subprocess.run(["systemctl", "restart", "inputplumber.service"], check=True, timeout=10)


def change(enabled, value):
    if type(enabled) is not bool or value not in TYPES:
        raise ValueError("Invalid controller setting")
    previous = PROFILE.read_text() if PROFILE.exists() else None
    targets = [value, "keyboard", "mouse"]
    if value in ("xb360", "xbox-series"):
        targets.append("touchpad")
    profile = TEMPLATE.read_text().replace("@TARGETS@", json.dumps(targets))
    try:
        write(PROFILE, profile if enabled else None)
        path = composite() if enabled and previous else None
        if path:
            bus("call", path, IFACE, "SetTargetDevices", "as", str(len(targets)), *targets)
        else:
            restart()
        wait_target(value if enabled else None)
        write(CONFIG, f"controller_type={value}\n")
    except Exception:
        write(PROFILE, previous)
        restart()
        raise


if __name__ == "__main__" and PROFILE.exists():
    wait_target(selected(), timeout=15)
