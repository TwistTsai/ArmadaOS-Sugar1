"""Forward CST3640 MT slots to the secondary Plasma Wayland seat."""
import fcntl
import os
import re
import select
import signal
import socket
import struct
import subprocess
import time
from pathlib import Path
from rotate import HALL, RUNTIME, msg, replies, u

DISPLAY = 'armada-plasma-bottom'
EV = struct.Struct('llHHi')
CONFIG = Path.home()/'.config/sugar1-mobile/armada/plasma/bottom/kwinoutputconfig.json'


def string(value):
    raw = value.encode() + b'\0'
    return u(len(raw)) + raw.ljust((len(raw)+3) & ~3, b'\0')


def size():
    env = dict(os.environ, WAYLAND_DISPLAY=DISPLAY, LC_ALL='C')
    info = subprocess.check_output(['wayland-info'], env=env, text=True, timeout=4)
    sizes = re.findall(r'logical_width: (\d+), logical_height: (\d+)', info)
    if len(sizes) != 1:
        raise RuntimeError('Waiting for a single secondary output')
    return tuple(map(int, sizes[0]))


def connect(sock):
    sock.settimeout(3)
    sock.connect(str(RUNTIME/DISPLAY))
    sock.sendall(msg(1, 1, u(2)) + msg(1, 0, u(3)))
    name = 'org_kde_kwin_fake_input'
    gid = None
    for obj, op, data in replies(sock, 3):
        if obj == 2 and op == 0 and data[4:-4] == string(name) and struct.unpack_from('I', data, len(data)-4)[0] >= 2:
            gid = struct.unpack_from('I', data)[0]
    if gid is None:
        raise RuntimeError('KWin touch protocol missing')
    sock.sendall(msg(2, 0, u(gid)+string(name)+u(2, 4)) +
                 msg(4, 0, string('Armada Control')+string('Secondary touchscreen')) +
                 msg(1, 0, u(5)))
    list(replies(sock, 5))


def coords(x, y, side, bounds):
    a, b = (y, 1079-x) if side == '1' else (1239-y, x)
    w, h = bounds
    return (min(max(a, 0), 1239)*w*256//1240,
            min(max(b, 0), 1079)*h*256//1080)


class Contacts:
    def __init__(self):
        self.slot = 0
        self.raw = {}
        self.sent = {}

    def event(self, typ, key, value):
        if typ == 3:
            if key == 47:
                self.slot = value
            elif key in (53, 54, 57):
                self.raw.setdefault(self.slot, {})[key] = value
        elif typ == 1 and key == 330 and not value:
            for point in self.raw.values():
                point[57] = -1

    def frame(self, side, bounds):
        result = bytearray()
        now = {}
        for slot, point in self.raw.items():
            if point.get(57, -1) >= 0 and 53 in point and 54 in point:
                now[slot] = (point[57], *coords(point[53], point[54], side, bounds))
        for slot, old in self.sent.items():
            if slot not in now or now[slot][0] != old[0]:
                result += msg(4, 6, u(slot))
        for slot, current in now.items():
            old = self.sent.get(slot)
            if old != current:
                op = 4 if not old or old[0] != current[0] else 5
                result += msg(4, op, u(slot, *current[1:]))
        self.sent = now
        if result:
            result += msg(4, 8, b'')
        return result


def main():
    signal.signal(signal.SIGTERM, lambda *_: exit(0))
    while not (RUNTIME/DISPLAY).is_socket():
        time.sleep(.25)
    while True:
        dev = next((p.name for p in Path('/sys/class/input').glob('event*')
                    if 'CST3640' in (p/'device/name').read_text()), None)
        if dev:
            break
        time.sleep(.25)
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock, open('/dev/input/'+dev,'rb',buffering=0) as f:
        connect(sock)
        fcntl.ioctl(f.fileno(), 0x40044590, 1)  # EVIOCGRAB only on CST3640
        bounds = size()
        stamp = CONFIG.stat().st_mtime_ns
        print('KWin touch ready', dev, bounds, flush=True)
        contacts = Contacts()
        side = '0'
        while True:
            ready = select.select([f, sock], [], [], 2)[0]
            if sock in ready:
                if not sock.recv(4096):
                    raise ConnectionError('KWin stopped')
            if f not in ready:
                continue
            buf = f.read(EV.size*64)
            if not buf:
                raise ConnectionError('CST3640 disconnected')
            for _, _, typ, key, value in EV.iter_unpack(buf):
                if typ == 0 and key == 3:
                    raise ConnectionError('evdev dropped events')
                if typ == 0 and key == 0:
                    if not contacts.sent:
                        side = HALL.read_text().strip()
                        updated = CONFIG.stat().st_mtime_ns
                        if stamp != updated:
                            bounds = size()
                            stamp = updated
                    packet = contacts.frame(side, bounds)
                    if packet:
                        sock.sendall(packet)
                else:
                    contacts.event(typ, key, value)


if __name__ == '__main__':
    main()
