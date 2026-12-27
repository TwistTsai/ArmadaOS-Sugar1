import asyncio, configparser, os, subprocess, tempfile, time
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
def status():
    try: side={'0':'逆时针 90°','1':'顺时针 90°'}.get(HALL.read_text().strip(),'未知')
    except OSError: side='未检测到'
    enabled=session('is-active','--quiet','sugar1-plasma.service',check=False).returncode==0
    ready=LEASE.is_socket() and session('is-active','--quiet','gamescope-session-plus@steam.service',check=False).returncode==0
    try:
        data=telemetry()
    except Exception as e:
        data=dict(profile='温控暂不可用',curve='',rpm='—',pwm='—',temp='—',warning=str(e))
    return dict(data,side=side,enabled=enabled,ready=ready)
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
            if key=='fan': await asyncio.to_thread(fan,value)
            elif key=='screen': await asyncio.to_thread(screen,value)
            else: raise ValueError('未知操作')
            return await self.status()
