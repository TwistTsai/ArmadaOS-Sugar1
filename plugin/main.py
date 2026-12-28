import json, asyncio, configparser, os, subprocess, tempfile, time
from pathlib import Path

BASE=Path('/usr/share/armada/power-profiles.conf')
OVERRIDE=Path('/etc/armada/power-profiles.conf')
HALL=Path('/sys/bus/platform/devices/gamepad_upgrade/gamepad_status')
LEASE=Path('/tmp/gamescope-lease.sock')
CURVES=('relaxed','moderate','aggressive')
TUNED={
    'moderate':'96:255,90:204,84:153,78:104,72:88,55:72,0:72',
    'aggressive':'90:255,85:208,80:160,74:128,66:112,45:96,0:96',
}
PROFILES=('eco','balanced','performance')
def run(*args,check=True):
    # Decky's bundled Python and library paths must not leak into host GI.
    env={'PATH':'/usr/bin:/usr/sbin','LANG':'C.UTF-8'}
    result=subprocess.run(args,text=True,capture_output=True,timeout=18,env=env)
    if check and result.returncode:
        raise RuntimeError(f'{args[0]}: {result.stderr.strip()[-400:] or result.returncode}')
    return result
def session(*args,check=True):
    return run('/usr/bin/runuser','-u','armada','--','env','XDG_RUNTIME_DIR=/run/user/1000','DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus','/usr/bin/systemctl','--user',*args,check=check)
def power():
    return dict(line.split('=',1) for line in run('/usr/bin/armada-power','status').stdout.splitlines() if '=' in line)
def telemetry():
    p=power()
    profile=p['profile']
    c=configparser.ConfigParser(interpolation=None)
    c.read([BASE,OVERRIDE])
    return dict(profile=profile,curve=c.get('profile.'+profile.lower(),'fan_curve',fallback='').removeprefix('sugar1_'),rpm=p['fan_rpm'],pwm=p['fan_pwm'],temp=p['temperature'],warning='')
# The firmware does not reliably echo lighting commands. Cache only completed
# writes and keep the last requested settings separate from live device presence.
RGB_STATE = Path('/var/lib/sugar1-controls/rgb.json')
RGB_LED = Path('/sys/class/leds/oxp:rgb:joystick_rings/device')
RGB_DESC = bytes.fromhex('0600ff0901a101090215002600ff750895408106090215002600ff750895409106c0')
RGB_DEFAULT = dict(on=False, mode=-1, level=2, color=[248,72,9])


def rgb_node():
    dev = RGB_LED.resolve(strict=True)
    if ('HID_ID=0003:00001A86:0000FE00' not in (dev/'uevent').read_text().splitlines()
            or (dev.parent/'bInterfaceNumber').read_text().strip() != '02'
            or (dev/'report_descriptor').read_bytes() != RGB_DESC):
        raise RuntimeError('手柄 HID 接口不匹配')
    nodes = list((dev/'hidraw').glob('hidraw*'))
    if len(nodes) != 1:
        raise RuntimeError('找不到唯一的手柄灯效接口')
    return Path('/dev') / nodes[0].name


def rgb_validate(cfg):
    if (not isinstance(cfg, dict) or cfg.keys() != RGB_DEFAULT.keys()
            or type(cfg['on']) is not bool
            or type(cfg['mode']) is not int or not -1 <= cfg['mode'] <= 9
            or type(cfg['level']) is not int or not 1 <= cfg['level'] <= 4
            or not isinstance(cfg['color'], list) or len(cfg['color']) != 3
            or not all(type(v) is int and 0 <= v <= 255 for v in cfg['color'])):
        raise ValueError('灯光参数无效')
    return cfg


def rgb_status():
    try:
        cfg = rgb_validate(json.loads(RGB_STATE.read_text()))
        saved = True
    except (OSError, ValueError):
        cfg, saved = RGB_DEFAULT, False
    try:
        available = rgb_node().exists()
    except (OSError, RuntimeError):
        available = False
    return dict(**cfg, saved=saved, available=available)


def rgb_reports(cfg):
    rgb_validate(cfg)
    def report(code):
        # The leading zero is the hidraw report ID, not part of the 64 USB bytes.
        buf = bytearray(65)
        buf[1:5] = bytes([0xb8, 0x3f, 1, code])
        buf[-2:] = b'\x3f\xb8'
        return buf
    power = report(0xfd)
    power[5:8] = bytes([cfg['on'], 5, cfg['level']])
    if not cfg['on']:
        return [power]
    if cfg['mode'] == -1:
        effect = report(0xfe)
        effect[9:11] = b'\xfe\xfe'
        effect[13:16] = bytes(cfg['color'])
    else:
        # OneXConsole X1/h.java, standalone preset picker.
        effect = report(cfg['mode'])
        effect[6] = 2
    return [power, effect]


def rgb_apply(cfg):
    reports = rgb_reports(cfg)
    node = rgb_node()
    RGB_STATE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=RGB_STATE.parent, delete=False) as tmp:
        path = Path(tmp.name)
    try:
        path.write_text(json.dumps(cfg))
        with node.open('r+b', buffering=0) as dev:
            for packet in reports:
                if os.write(dev.fileno(), packet) != len(packet):
                    raise OSError('手柄灯效指令写入不完整')
                time.sleep(.25)
        os.replace(path, RGB_STATE)
    finally:
        path.unlink(missing_ok=True)


def status():
    try: side={'0':'逆时针 90°','1':'顺时针 90°'}.get(HALL.read_text().strip(),'未知')
    except OSError: side='未检测到'
    enabled=session('is-active','--quiet','sugar1-plasma.service',check=False).returncode==0
    ready=LEASE.is_socket() and session('is-active','--quiet','gamescope-session-plus@steam.service',check=False).returncode==0
    try:
        data=telemetry()
    except Exception as e:
        data=dict(profile='温控暂不可用',curve='',rpm='—',pwm='—',temp='—',warning=str(e))
    return dict(data,rgb=rgb_status(),side=side,enabled=enabled,ready=ready)
def write(text):
    with tempfile.NamedTemporaryFile('w',dir=OVERRIDE.parent,delete=False) as f:
        f.write(text)
        f.flush()
        os.fchmod(f.fileno(),0o644)
        os.fsync(f.fileno())
    os.replace(f.name,OVERRIDE)
def fan(curve):
    if curve not in CURVES: raise ValueError('未知曲线')
    profile=power()['profile'].lower()
    if profile not in PROFILES: raise ValueError('未知性能档')
    old=OVERRIDE.read_text() if OVERRIDE.exists() else None
    c=configparser.ConfigParser(interpolation=None)
    c.read_string(old or '')
    section='profile.'+profile
    if not c.has_section(section): c.add_section(section)
    selected=curve
    if curve in TUNED:
        selected='sugar1_'+curve
        key='fan_curve.'+selected
        if not c.has_section(key): c.add_section(key)
        c.set(key,'curve',TUNED[curve])
    c.set(section,'fan_curve',selected)
    import io
    stream=io.StringIO()
    c.write(stream,space_around_delimiters=False)
    write(stream.getvalue())
    try:
        run('/usr/bin/armada-power','reload')
        if not OVERRIDE.exists() or power()['fan_mode']!='managed': raise RuntimeError('温控配置被拒绝')
    except Exception:
        if old is None: OVERRIDE.unlink(missing_ok=True)
        else: write(old)
        run('/usr/bin/armada-power','reload',check=False)
        raise
def screen(value):
    if value=='off':
        session('stop','sugar1-plasma.service','sugar1-bottom.service')
    elif value=='on':
        if not LEASE.is_socket() or session('is-active','--quiet','gamescope-session-plus@steam.service',check=False).returncode!=0: raise RuntimeError('游戏模式尚未分配 DSI-1')
        try:
            session('start','sugar1-plasma.service')
            time.sleep(1.5)
            if not status()['enabled']: raise RuntimeError('小屏 Plasma 启动失败')
        except Exception:
            session('stop','sugar1-plasma.service','sugar1-bottom.service',check=False)
            raise
    else: raise ValueError('无效状态')
class Plugin:
    async def _main(self):
        self.lock=asyncio.Lock()
    async def status(self):
        return await asyncio.to_thread(status)
    async def change(self,key,value):
        async with self.lock:
            if key=='rgb': await asyncio.to_thread(rgb_apply,value)
            elif key=='fan': await asyncio.to_thread(fan,value)
            elif key=='screen': await asyncio.to_thread(screen,value)
            else: raise ValueError('未知操作')
            return await self.status()
