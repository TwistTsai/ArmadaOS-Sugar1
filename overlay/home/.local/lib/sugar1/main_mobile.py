"""Follow the controller on Sugar 1's standalone Plasma Mobile output."""
import subprocess
import time
from pathlib import Path

HALL = Path('/sys/bus/platform/devices/gamepad_upgrade/gamepad_status')


def follow(samples, apply, clock=time.monotonic):
    previous = applied = None
    retry = 0
    for value in samples:
        side = {'0': 'left', '1': 'right'}.get(value)
        stable = side == previous
        previous = side
        if not side or not stable or side == applied or clock() < retry:
            continue
        if apply(side):
            applied = side
            print('DSI-2', side, flush=True)
        else:
            applied = None
            retry = clock() + 5


def samples():
    while True:
        time.sleep(.18)
        try:
            yield HALL.read_text().strip()
        except OSError:
            yield None


def rotate(side):
    try:
        subprocess.run(['kscreen-doctor', f'output.DSI-2.rotation.{side}'],
                       check=True, timeout=5)
        return True
    except (subprocess.SubprocessError, OSError) as error:
        print(error, flush=True)
        return False


if __name__ == '__main__':
    follow(samples(), rotate)
