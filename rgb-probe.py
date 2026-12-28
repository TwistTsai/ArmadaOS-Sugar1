"""Sugar 1 USB interface 2. Capture only lighting replies, never input events."""
import os
import select
import time
from pathlib import Path


def device():
    led = Path('/sys/class/leds/oxp:rgb:joystick_rings/device').resolve(strict=True)
    assert 'HID_ID=0003:00001A86:0000FE00' in (led/'uevent').read_text().splitlines()
    assert (led.parent/'bInterfaceNumber').read_text().strip() == '02'
    assert (led/'report_descriptor').read_bytes() == bytes.fromhex(
        '0600ff0901a101090215002600ff750895408106090215002600ff750895409106c0')
    node, = (led/'hidraw').glob('hidraw*')
    return Path('/dev')/node.name


def frame(payload):
    packet = bytearray(64)
    packet[:3] = b'\xb8\x3f\x01'
    packet[3:3+len(payload)] = payload
    packet[62:] = b'\x3f\xb8'
    return bytes(packet)


def switch(on, level):
    return frame(bytes([0xfd, int(on), 5, level]))


def color(rgb):
    payload = bytearray(12)
    payload[0] = payload[5] = payload[6] = 0xfe
    payload[9:12] = bytes(rgb)
    return frame(payload)


def send(fd, packet):
    # Unnumbered HID reports need a leading zero for the hidraw write API.
    if os.write(fd, b'\0' + packet) != 65:
        raise IOError('short HID write')
    time.sleep(.25)


def read_state(fd):
    send(fd, frame(bytes([0xfc, 0, 2])))
    until = time.monotonic() + .7
    while time.monotonic() < until:
        if not select.select([fd], [], [], .08)[0]:
            continue
        data = os.read(fd, 65)
        if not data:
            raise IOError('disconnected')
        if len(data) == 64 and data[:2] == b'\xb8\x3f' and data[3] == 0xfc:
            print('FC', data.hex(' '), flush=True)
            return data
    raise TimeoutError('no B8 FC reply')


def probe(fd):
    before = read_state(fd)
    # Only switch power/brightness. Keep the existing effect and color.
    on, speed, level = before[4:7]
    if on not in (0, 1) or speed != 5 or level not in range(1, 5):
        print('unconfirmed reply layout, read only')
        return
    try:
        for state, brightness in [(1, 3), (0, 3), (1, 3)]:
            print('ON' if state else 'OFF', flush=True)
            send(fd, switch(state, brightness))
            read_state(fd)
            time.sleep(1.5)
    finally:
        send(fd, switch(on, level))
        after = read_state(fd)
        print('restored' if after[4:7] == before[4:7] else 'check restore')


if __name__ == '__main__':
    with device().open('r+b', buffering=0) as dev:
        probe(dev.fileno())
