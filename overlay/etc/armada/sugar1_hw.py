from collections import deque
import fcntl
import json
import struct
import subprocess
import sys
import time
from pathlib import Path

BAT = Path('/sys/class/power_supply/battery')
USB = BAT.parent / 'qcom-battmgr-usb'
MODE = Path('/sys/power/mem_sleep')
SLEEP_OVERRIDE = Path('/run/systemd/sleep.conf.d/95-sugar1.conf')
CURRENT = BAT / 'constant_charge_current'
START = BAT / 'charge_control_start_threshold'
END = BAT / 'charge_control_end_threshold'
STATE = Path('/var/lib/armada/sugar1-hw')
RUN = Path('/run/armada/sugar1-hw')
BYPASS = RUN / 'restore-current'
RESTORING = RUN / 'restore-pending'
# Sugar 1's fourth Android thermal mitigation level is 100 mA.
BYPASS_UA = 100_000
RESTORE_TRIES = 3
GAIN = STATE / 'haptic'
CHASSIS_PREF = STATE / 'chassis-only'
CHASSIS_MODE = Path('/sys/module/xpad/parameters/sugar1_chassis_only')
AUTO = STATE / 'auto'
POWER = '/usr/bin/armada-power'
COOLING = RUN / 'cooling'
COOL_LIMIT = 46000


def read(path, default=''):
    try:
        return path.read_text().strip()
    except OSError:
        return default


def save(path, value):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(str(value)+'\n')
    tmp.replace(path)


def number(path):
    return int(read(path))


def checked(path, value):
    path.write_text(str(value)+'\n')
    # The PMIC ramps current asynchronously; immediate reads can still show the old limit.
    deadline = time.monotonic() + (6 if path == CURRENT else .5)
    while number(path) != value:
        if time.monotonic() >= deadline:
            raise RuntimeError(f'{path.name} rejected {value}')
        time.sleep(.15)


def restore_charge(retry=False):
    if not BYPASS.exists():
        return
    attempts = optional(RESTORING) or 0
    if not retry:
        attempts = 0
        save(RESTORING, attempts)
    online = read(USB/'online') == '1'
    if not online and retry:
        if attempts:
            save(RESTORING, 0)
        return
    current = optional(CURRENT)
    maximum = optional(BAT/'constant_charge_current_max')
    saved = optional(BYPASS)
    if current is None or not maximum or not saved:
        return
    target = min(saved, maximum)
    if target <= BYPASS_UA:
        return
    status = read(BAT/'status')
    measured = optional(BAT/'current_now')
    charging = status == 'Charging' and measured is not None and measured > 0
    pct, start = optional(BAT/'capacity'), optional(START)
    held = status == 'Full' or (pct is not None and start is not None and 50 <= start <= pct <= 100)
    if current > BYPASS_UA and (charging or held) and online and retry:
        BYPASS.unlink()
        RESTORING.unlink(missing_ok=True)
        print(f'Sugar 1: restored charge policy, {status}, {measured} uA', flush=True)
        return
    if attempts >= RESTORE_TRIES:
        return
    # Only undo a limit imposed by this service, including the old zero setting.
    if current in (0, BYPASS_UA):
        if read(BAT/'health') not in ('', 'Good', 'Unknown'):
            return
        save(RESTORING, attempts + 1)
        try:
            checked(CURRENT, target)
        except (OSError, ValueError, RuntimeError) as exc:
            print(f'Sugar 1: charge restoration pending: {exc}', flush=True)
    elif online:
        save(RESTORING, attempts + 1)
    if attempts + 1 == RESTORE_TRIES and online:
        print(f'Sugar 1: charge check: previous limit={current}, target={target}, '
              f'status={status}, current={measured}, capacity={pct}, start={start}', flush=True)


def bypass(on):
    if not on:
        restore_charge()
        return
    if number(USB/'online') != 1 or number(BAT/'capacity') < 25:
        raise ValueError('Connect USB power and charge to at least 25%')
    if BYPASS.exists():
        if RESTORING.exists():
            raise RuntimeError('Waiting for charging recovery')
        return
    current = number(CURRENT)
    if not BYPASS_UA < current <= number(BAT/'constant_charge_current_max'):
        raise RuntimeError('No valid charging current to restore')
    save(BYPASS, current)
    try:
        checked(CURRENT, BYPASS_UA)
    except Exception:
        restore_charge()
        raise


def check_bypass():
    if not BYPASS.exists():
        return
    if RESTORING.exists():
        restore_charge(retry=True)
    elif (read(USB/'online') != '1' or number(BAT/'capacity') <= 20
          or optional(CURRENT) != BYPASS_UA):
        restore_charge()


def charge_limit(value):
    start, end = number(START), number(END)
    if not 50 <= start < end <= 100:
        raise RuntimeError('Unknown original charge thresholds')
    def apply(low, high):
        checked(END, high)
        checked(START, low)
        if number(END) != high:
            raise RuntimeError('Charge threshold mismatch')
    try:
        apply(value-10, value)
    except Exception:
        apply(start, end)
        raise


def motor():
    for node in Path('/sys/class/input').glob('event*'):
        if read(node/'device/name') == 'aw86927-haptics':
            return Path('/dev/input')/node.name


def set_chassis_only(enabled):
    flag = 'Y' if enabled else 'N'
    if read(CHASSIS_MODE) != flag:
        CHASSIS_MODE.write_text(flag + '\n')
        if read(CHASSIS_MODE) != flag:
            raise RuntimeError('Grip motor setting rejected')


def haptic(value):
    path = motor()
    if not path:
        raise RuntimeError('AW86927 unavailable')
    with path.open('wb', buffering=0) as f:
        f.write(struct.pack('@llHHi',0,0,21,96,value*65535//100))


def power(*args):
    return subprocess.check_output([POWER,*args],text=True,timeout=4).strip()


def profile():
    data = dict(line.split('=',1) for line in power('status').splitlines() if '=' in line)
    return data['profile'].lower(),int(data['temperature']),data.get('suspended')=='True'


def decide(temp, battery, capacity, online, previous):
    if temp >= 80 or battery >= 420 or (not online and capacity <= 20):
        return 'eco'
    if previous == 'eco' and (temp >= 70 or battery >= 390 or (not online and capacity <= 25)):
        return 'eco'
    return 'balanced'


def adaptive():
    previous = RUN/'managed'
    if not AUTO.exists() and not previous.exists():
        return
    current, temp, suspended = profile()
    if suspended:
        return
    if not AUTO.exists():
        if current == read(previous):
            restore = read(RUN/'baseline')
            if restore in ('eco','balanced','performance'):
                power('profile',restore)
        previous.unlink(missing_ok=True)
        return
    if previous.exists() and current != read(previous):
        AUTO.unlink()
        previous.unlink()
        return
    if not previous.exists():
        save(RUN/'baseline',current)
    target = decide(temp,number(BAT/'temp'),number(BAT/'capacity'),number(USB/'online'),read(previous))
    if current != target:
        power('profile',target)
        if profile()[0] != target:
            raise RuntimeError('Profile switch failed')
    if read(previous) != target:
        save(previous,target)


def sleep_mode(value):
    choices = MODE.read_text().replace('[','').replace(']','').split()
    if value not in choices:
        raise ValueError('Sleep mode unavailable')
    MODE.write_text(value+'\n')
    if '['+value+']' not in MODE.read_text():
        raise RuntimeError('Sleep mode not applied')


def optional(path):
    try:
        return int(path.read_text())
    except (OSError, ValueError):
        return None


# Reuse Armada Control's status polling without scheduling background wakeups.
current_samples = deque(maxlen=6)


def time_estimate(ua, charge, full, online, limit, pct, status, bypass):
    now = time.monotonic()
    charging = (online and status == 'Charging' and pct < limit and full is not None
                and full > 0 and ua is not None and ua > 50000)
    discharge = ua is not None and ua < -50000 and status == 'Discharging'
    if bypass or charge is None or charge < 0 or not (discharge or charging):
        current_samples.clear()
        return None, None, 0
    key = (online, limit, charging, suspend_success())
    if current_samples and (current_samples[-1][0] != key or now-current_samples[-1][1] > 30):
        current_samples.clear()
    while current_samples and now-current_samples[0][1] > 65:
        current_samples.popleft()
    if not current_samples or now-current_samples[-1][1] >= 5:
        current_samples.append((key, now, abs(ua)))
    mean = sum(s[2] for s in current_samples) / len(current_samples)
    span = round(current_samples[-1][1]-current_samples[0][1])
    if charging:
        remaining = full * limit / 100 - charge
        return None, max(1, round(remaining*60/mean)) if remaining > 0 else None, span
    return max(1, round(charge*60/mean)), None, span


def battery_info(online, limit, pct, bypass):
    # battmgr power_now can be stale. Signed current is positive on charge.
    def power_at(node):
        uv, ua = optional(node/'voltage_now'), optional(node/'current_now')
        watts = round(uv*ua/1e12, 2) if uv and uv > 0 and ua is not None else None
        return uv, ua, watts

    uv, ua, watts = power_at(BAT)
    charge = optional(BAT/'charge_now')
    full = optional(BAT/'charge_full')
    health = optional(BAT/'state_of_health')
    cycles = optional(BAT/'cycle_count')
    status = read(BAT/'status')
    minutes, to_limit, span = time_estimate(ua, charge, full, online, limit, pct, status, bypass)
    return dict(volts=round(uv/1e6, 3) if uv and uv > 0 else None,
                ma=round(ua/1000) if ua is not None else None, watts=watts,
                usbWatts=power_at(USB)[2] if online else None,
                health=health if health is not None and 0 <= health <= 100 else None,
                cycles=cycles if cycles is not None and cycles >= 0 else None,
                fullMah=round(full/1000) if full and full > 0 else None,
                minutes=minutes, toLimit=to_limit, windowSeconds=span, status=status)


def sample():
    return [int(time.clock_gettime(time.CLOCK_BOOTTIME)), optional(BAT/'charge_now'),
            optional(USB/'online'), optional(BAT/'capacity'), optional(BAT/'charge_full')]


def sleep_summary(before, after):
    t, q, plug, pct, full = before
    end, charge, online, remaining, _ = after
    seconds = max(0, end-t)
    text = f'{seconds//3600}h {seconds//60%60}m {seconds%60}s'
    if pct is not None and remaining is not None:
        text += f' · {pct}% → {remaining}%'
    if plug == online == 0 and seconds >= 60 and q is not None and charge is not None and q > charge >= 0:
        used = (q-charge)/1000
        text += f' · {used:.2f} mAh · {used*3600/seconds:.1f} mA'
        if full and full > 0:
            text += f' · {(q-charge)*360000/(full*seconds):.2f}%/h'
    return text


def suspend_success():
    return optional(Path('/sys/power/suspend_stats/success'))


def log_wake(before, after, previous_success):
    success = suspend_success()
    if previous_success is not None and success == previous_success:
        print('Sugar 1: suspend did not complete', flush=True)
        return None
    irq = read(Path('/sys/power/pm_wakeup_irq'), '0')
    source = next((line.split(':', 1)[1].strip().split()[-1]
                   for line in read(Path('/proc/interrupts')).splitlines()
                   if line.split(':', 1)[0].strip() == irq and line.split(':', 1)[1].strip()),
                  'unknown')
    print(f'Sugar 1: resumed after {after[0]-before[0]} s, '
          f'wake IRQ {irq} ({source}), USB online {before[2]} → {after[2]}',
          flush=True)

    return source


def sleep_group(path):
    try:
        group = json.loads(read(path))
        if isinstance(group, dict) and group.get('version') == 1:
            return group
    except ValueError:
        pass
    return None


def net_discharge(total, start, end):
    if total is None or start is None or end is None or min(start, end) < 0:
        return None
    return total + start - end


def record_sleep(before, after, source):
    current = RUN/'sleep-group'
    if before[2] != 0 or after[2] != 0:
        current.unlink(missing_ok=True)
        return
    group = sleep_group(current)
    if group:
        gap = before[0] - group['end']
        if not 0 <= gap <= 20*60:
            group = None
    if not group:
        group = dict(version=1, count=0, unknown=0, sleeping=0, awake=0,
                     sleepUah=0, awakeUah=0, startPct=before[3])
    else:
        group['awake'] += gap
        group['awakeUah'] = net_discharge(group['awakeUah'], group['charge'], before[1])
    group['sleeping'] += after[0] - before[0]
    group['sleepUah'] = net_discharge(group['sleepUah'], before[1], after[1])
    group['count'] += 1
    group['unknown'] += int(source == 'unknown')
    group.update(end=after[0], charge=after[1], endPct=after[3],
                 ended=time.strftime('%m-%d %H:%M'))
    save(current,json.dumps(group))
    if group['count'] >= 2:
        save(STATE/'last-sleep-group',json.dumps(group))



def status():
    modes = MODE.read_text().split()
    current, temp, _ = profile()
    online, limit, pct = number(USB/'online') == 1, number(END), number(BAT/'capacity')
    restoring = BYPASS.exists() and RESTORING.exists()
    bypassed = BYPASS.exists() and not restoring and optional(CURRENT) == BYPASS_UA
    return dict(battery=battery_info(online, limit, pct, bypassed), deep='[deep]' in modes, canDeep='deep' in MODE.read_text(),
                sleepGroup=sleep_group(STATE/'last-sleep-group'),
                lastSleep=read(STATE/'last-sleep'), longSleep=read(STATE/'last-long-sleep'), limit=limit, start=number(START),
                bypass=bypassed, online=online, restoring=restoring,
                restoreDelayed=restoring and (optional(RESTORING) or 0) >= RESTORE_TRIES,
                percent=pct, batteryTemp=number(BAT/'temp')/10,
                chassisOnlySupported=CHASSIS_MODE.exists(), chassisOnly=read(CHASSIS_MODE)=='Y',
                haptic=int(read(GAIN,'100')), motor=bool(motor()), mirror=(STATE/'mirror').exists(), auto=AUTO.exists(),
                profile=current, temp=temp, ssc=Path('/run/armada/ssc/sensors/registry').is_dir())


def chip_sensors():
    return [zone / 'temp' for zone in Path('/sys/class/thermal').glob('thermal_zone*')
            if read(zone / 'type').startswith(('cpu', 'gpu', 'mem', 'video'))
            and (zone / 'temp').exists()]


def peak_temperature(sensors):
    values = [number(path) for path in sensors]
    if not values or min(values) <= 0:
        raise RuntimeError('Sugar 1: invalid chip temperature')
    return max(values)


def sleep_snapshot():
    save(RUN/'before',json.dumps({'battery': sample(), 'success': suspend_success()}))


def blank_panels():
    # Keep the original brightness and leave an already-off secondary panel alone.
    active = [p.name for p in Path('/sys/class/backlight').glob('ae9*.dsi.0')
              if read(p/'bl_power') == '0']
    save(RUN/'blanked', json.dumps(active))
    for name in active:
        checked(Path('/sys/class/backlight')/name/'bl_power', 4)


def restore_panels():
    marker = RUN/'blanked'
    if marker.exists():
        for name in json.loads(read(marker)):
            path = Path('/sys/class/backlight')/name/'bl_power'
            if read(path) == '4':
                path.write_text('0\n')
        marker.unlink()


def cool_before_sleep():
    env = subprocess.check_output(['/usr/libexec/armada/device-env'], text=True, timeout=4)
    if 'ARMADA_SUSPEND_MODE=s2idle' not in env.splitlines():
        return
    mode = 'deep' if SLEEP_OVERRIDE.exists() else 's2idle'
    sensors = chip_sensors()
    peak = peak_temperature(sensors)
    entry = int(read(RUN/'entry-peak', '0'))
    if max(peak, entry) <= COOL_LIMIT:
        return
    fan = next(path for path in Path('/sys/class/hwmon').glob('hwmon*')
               if read(path/'name') == 'pwmfan')
    start = time.monotonic()
    blank_panels()
    print(f'Sugar 1: cooling before {mode}, entry={entry/1000:.1f} C, '
          f'peak={peak/1000:.1f} C, panels blanked', flush=True)
    save(COOLING, COOL_LIMIT)
    power('suspend')
    while time.monotonic() - start < 120:
        peak = peak_temperature(sensors)
        if peak < COOL_LIMIT and number(fan/'pwm1') == 0 and number(fan/'fan1_input') == 0:
            # Recheck after the tachometer reports coast-down.
            if peak_temperature(sensors) < COOL_LIMIT:
                print(f'Sugar 1: ready for {mode}, peak={peak/1000:.1f} C, '
                      f'PWM=0 RPM=0 after {time.monotonic()-start:.1f} s', flush=True)
                sleep_snapshot()
                return
        time.sleep(.5)
    raise RuntimeError(f'Sugar 1: cooling timed out at {peak/1000:.1f} C, cancelling suspend')


def execute(key, value=None):
    RUN.mkdir(parents=True,exist_ok=True)
    STATE.mkdir(parents=True,exist_ok=True)
    if key == 'cool':
        try:
            return cool_before_sleep()
        except Exception:
            (RUN/'before').unlink(missing_ok=True)
            raise
    if key == 'unfreeze':
        try:
            if COOLING.exists():
                COOLING.unlink()
                power('resume')
        finally:
            restore_panels()
        return
    with (RUN/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if key=='boot':
            if (STATE/'sleep').exists():
                sleep_mode(read(STATE/'sleep'))
            if GAIN.exists() and motor():
                haptic(number(GAIN))
        elif key=='tick':
            group = sleep_group(RUN/'sleep-group')
            if group and (time.clock_gettime(time.CLOCK_BOOTTIME)-group['end'] > 1200
                          or read(USB/'online') == '1'):
                (RUN/'sleep-group').unlink(missing_ok=True)
            check_bypass()
            adaptive()
        elif key=='pre':
            # Armada suspend-dispatch writes s2idle just before systemd-sleep.
            # Apply the user's selection at the final writer, for this cycle only.
            SLEEP_OVERRIDE.unlink(missing_ok=True)
            (RUN/'entry-peak').unlink(missing_ok=True)
            if read(STATE/'sleep') == 'deep' and 'deep' in MODE.read_text():
                SLEEP_OVERRIDE.parent.mkdir(parents=True, exist_ok=True)
                save(SLEEP_OVERRIDE, '[Sleep]\nMemorySleepMode=deep')
            save(RUN/'asleep',1)
            bypass(False)
            sleep_snapshot()
            save(RUN/'entry-peak', peak_temperature(chip_sensors()))
        elif key=='post':
            SLEEP_OVERRIDE.unlink(missing_ok=True)
            (RUN/'entry-peak').unlink(missing_ok=True)
            (RUN/'asleep').unlink(missing_ok=True)
            if GAIN.exists() and motor():
                haptic(number(GAIN))
            if (RUN/'before').exists():
                record = json.loads(read(RUN/'before'))
                before = record['battery'] if isinstance(record, dict) else record
                after = sample()
                source = log_wake(before, after, record.get('success') if isinstance(record, dict) else None)
                (RUN/'before').unlink()
                if source is None:
                    return
                record_sleep(before, after, source)
                text = sleep_summary(before, after)
                print(f'Sugar 1: sleep battery {text}, charge_uAh={before[1]} → {after[1]}', flush=True)
                if after[0]-before[0] >= 3600:
                    save(STATE/'last-long-sleep',text)
                save(STATE/'last-sleep',text)
        elif key=='stop':
            bypass(False)
        elif key=='status':
            return status()
        elif key=='deep' and type(value) is bool:
            mode='deep' if value else 's2idle'
            sleep_mode(mode)
            save(STATE/'sleep',mode)
        elif key=='limit' and type(value) is int and value in (60,70,80,90,100):
            charge_limit(value)
        elif key=='bypass' and type(value) is bool:
            bypass(value)
        elif key=='haptic' and type(value) is int and 0<=value<=100:
            haptic(value)
            save(GAIN,value)
        elif key=='chassisOnly' and type(value) is bool:
            if value and (not motor() or not (STATE/'mirror').exists()):
                raise RuntimeError('Enable rumble mirroring first')
            if value:
                subprocess.run(['systemctl','is-active','--quiet','sugar1-haptics'],check=True,timeout=3)
            old = CHASSIS_PREF.exists()
            try:
                if value:
                    save(CHASSIS_PREF,1)
                else:
                    CHASSIS_PREF.unlink(missing_ok=True)
                set_chassis_only(value)
            except Exception:
                if old:
                    save(CHASSIS_PREF,1)
                else:
                    CHASSIS_PREF.unlink(missing_ok=True)
                raise
        elif key=='mirror' and type(value) is bool:
            flag = STATE/'mirror'
            if value:
                save(flag,1)
                try:
                    subprocess.run(['systemctl','start','sugar1-haptics'],check=True,timeout=8)
                except Exception:
                    flag.unlink(missing_ok=True)
                    raise
            else:
                CHASSIS_PREF.unlink(missing_ok=True)
                flag.unlink(missing_ok=True)
                subprocess.run(['systemctl','stop','sugar1-haptics'],check=True,timeout=8)
        elif key=='profile' and value in ('eco','balanced','performance'):
            power('profile',value)
            if profile()[0] != value:
                raise RuntimeError('Profile switch failed')
            AUTO.unlink(missing_ok=True)
            (RUN/'managed').unlink(missing_ok=True)
            (RUN/'baseline').unlink(missing_ok=True)
        elif key=='auto' and type(value) is bool:
            if value:
                save(AUTO,1)
            else:
                AUTO.unlink(missing_ok=True)
            try:
                adaptive()
            except Exception:
                AUTO.unlink(missing_ok=True)
                raise
        else:
            raise ValueError('Invalid hardware setting')


if __name__=='__main__':
    execute(sys.argv[1])
