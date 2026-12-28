"""Isolate the factory lighting power command without changing mode or RGB."""
from pathlib import Path
import os
import runpy
import select
import time

api = runpy.run_path(str(Path(__file__).with_name('rgb-probe.py')))
led = Path('/sys/class/leds/oxp:rgb:joystick_rings')


def replies(fd):
    end = time.monotonic() + .6
    state = None
    while time.monotonic() < end:
        if not select.select([fd], [], [], .05)[0]:
            continue
        data = os.read(fd, 65)
        if not data:
            raise IOError('disconnected')
        if data[:1] == b'\0':
            data = data[1:]
        if data[:1] == b'\xb8':
            print('RX', len(data), data.hex(' '))
            if len(data) == 64 and data[3] == 0xfc:
                state = data
    return state


def query(fd):
    print('query via hid-oxp')
    print('enabled:', (led/'enabled').read_text().strip())
    return replies(fd)


def power(fd, on, level):
    packet = api['switch'](on, level)
    print('TX', packet[:7].hex(' '))
    api['send'](fd, packet)
    print('USB write OK')
    replies(fd)


def pulse(fd):
    before = query(fd)
    # Factory switch packet does not select an effect or overwrite colors.
    saved = (0, 1)
    if before and before[4] in (0,1) and before[5] == 5 and 1 <= before[6] <= 4:
        saved = before[4], before[6]
    else:
        print('No confirmed saved state. End with OFF, level 1.')
    try:
        power(fd, 1, 4)
        query(fd)
        time.sleep(3)
    finally:
        power(fd, *saved)
        query(fd)
    print('done')


if __name__ == '__main__':
    print('Sugar 1 RGB power probe 2')
    node = api['device']()
    print('opening', node)
    with node.open('r+b', buffering=0) as dev:
        pulse(dev.fileno())
