"""Armada Control: apply GPIO65 on Game Mode entry and stable edges only."""
from pathlib import Path
import subprocess
import time

FOLD = Path('/sys/bus/platform/devices/sugar1_fold_hall/folded')
LEASE = Path('/tmp/gamescope-lease.sock')
GAME = 'gamescope-session-plus@steam.service'
PLASMA = 'sugar1-plasma.service'
BOTTOM = 'sugar1-bottom.service'


def ctl(*args):
    return subprocess.run(['systemctl', '--user', *args], timeout=22).returncode == 0


def apply(folded):
    if not ctl('is-active', '--quiet', GAME):
        return False
    if folded:
        return ctl('stop', PLASMA, BOTTOM)
    if not LEASE.is_socket():
        return False
    if not ctl('--job-mode=fail', 'start', PLASMA):
        return False
    time.sleep(1.5)
    return ctl('is-active', '--quiet', PLASMA)


class Switch:
    def __init__(self):
        self.last = self.candidate = None
        self.count = self.retry = 0

    def sample(self, value):
        if value != self.candidate:
            self.candidate = value
            self.count = 0
            self.retry = 0
        if value not in ('0', '1'):
            return
        self.count += 1
        if self.count < 3 or time.monotonic() < self.retry:
            return
        # A new stable edge cancels pending retries for the previous edge.
        if value == self.last:
            return
        self.last = None
        try:
            done = apply(value == '1')
        except (OSError, subprocess.TimeoutExpired) as exc:
            print(exc)
            done = False
        if done:
            self.last = value
            print('folded=' + value, 'off' if value == '1' else 'on')
        else:
            print('folded=' + value, 'not ready, retrying')
            self.retry = time.monotonic() + 3


if __name__ == '__main__':
    switch = Switch()
    while True:
        try:
            value = FOLD.read_text().strip()
        except OSError:
            value = None
        switch.sample(value)
        time.sleep(.15)
