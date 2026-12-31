"""Follow the controller Hall sensor with a stereo PipeWire filter."""
import json
import select
import subprocess
import time
from pathlib import Path

HALL = Path('/sys/bus/platform/devices/gamepad_upgrade/gamepad_status')
HALL_EVENT = Path('/dev/input/by-path/platform-gamepad_upgrade-event')
SUSPENDS = Path('/sys/power/suspend_stats/success')
SINK = 'sugar1-speakers'


def apply(layout):
    nodes = json.loads(subprocess.check_output(['pw-dump', SINK], timeout=6))
    node = next((item for item in nodes
                 if item.get('info', {}).get('props', {}).get('node.name') == SINK),
                None)
    if node is None:
        return False

    # Apply both outputs in one Props update. Use floats for SPA mixer controls.
    normal, swapped = (1.0, 0.0) if layout == '1' else (0.0, 1.0)
    gains = ['output_left:Gain 1', normal, 'output_left:Gain 2', swapped,
             'output_right:Gain 1', swapped, 'output_right:Gain 2', normal]
    subprocess.run(['pw-cli', 'set-param', str(node['id']), 'Props',
                    json.dumps({'params': gains})],
                   stdout=subprocess.DEVNULL, check=True, timeout=6)
    print(f'Sugar 1 speaker orientation set for Hall state {layout}')
    return True


def main():
    applied = None
    with HALL_EVENT.open('rb', buffering=0) as events:
        while True:
            try:
                layout = HALL.read_text().strip()
                # A resumed audio graph may have reset its gains even if Hall did not change.
                try:
                    generation = SUSPENDS.read_text().strip()
                except OSError:
                    generation = None
                state = (layout, generation)
                if layout in ('0', '1') and state != applied:
                    time.sleep(.18)
                    if layout == HALL.read_text().strip() and apply(layout):
                        applied = state
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                print(f'Could not set speaker orientation: {exc}')
                time.sleep(2)
            # Check again after resume in case the kernel suppressed a Hall edge.
            ready, _, _ = select.select([events], [], [], 4)
            if ready and not events.read(4096):
                raise OSError('Sugar 1 Hall input disconnected')


if __name__ == '__main__':
    main()
