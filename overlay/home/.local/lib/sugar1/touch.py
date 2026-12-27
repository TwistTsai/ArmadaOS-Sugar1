import ctypes as c, os, re, time, struct, signal
from pathlib import Path
runtime=Path(os.environ['XDG_RUNTIME_DIR'])
hall=Path('/sys/bus/platform/devices/gamepad_upgrade/gamepad_status')
name=re.search(r'^DISPLAY=(:[0-9]+)$',(runtime/'armada-bottom-env').read_text(),re.M)[1]
if name in (':0',':1'): raise RuntimeError('unexpected secondary display')
X=c.CDLL('libX11.so.6')
T=c.CDLL('libXtst.so.6')
X.XOpenDisplay.restype=c.c_void_p
d=c.c_void_p(X.XOpenDisplay(name.encode()))
if not d or (X.XDisplayWidth(d,0),X.XDisplayHeight(d,0))!=(1240,1080):raise RuntimeError('secondary not ready')
# The hide request lasts for this X connection on the leased display only.
F=c.CDLL('libXfixes.so.3')
X.XDefaultRootWindow.restype=c.c_ulong
F.XFixesHideCursor(d,c.c_ulong(X.XDefaultRootWindow(d)))
X.XSync(d,0)
print('secondary cursor hidden',name,flush=True)
def button(v):
    T.XTestFakeButtonEvent(d,1,v,0)
    X.XFlush(d)
def stop(*_):raise SystemExit
signal.signal(signal.SIGTERM,stop)
while True:
    dev=next((p.name for p in Path('/sys/class/input').glob('event*') if 'CST3640' in (p/'device/name').read_text()),None)
    if dev:break
    time.sleep(.25)
slot=0
x=y=None
down=held=False
print('CST3640',dev,name,flush=True)
try:
    with open('/dev/input/'+dev,'rb',buffering=0) as f:
        while True:
            _,_,t,k,v=struct.unpack('llHHi',f.read(24))
            if t==3:
                if k==47:slot=v
                elif slot==0:
                    if k==57:down=v>=0
                    if k==53:x=v
                    if k==54:y=v
            elif t==1 and k==330 and not v:down=False
            elif t==0 and k==0:
                if down and x!=None and y!=None:
                    if not held:side=hall.read_text().strip()
                    a,b=(y,1079-x) if side=='1' else (1239-y,x)
                    T.XTestFakeMotionEvent(d,0,a,b,0)
                    X.XFlush(d)
                    if not held:button(1);held=True
                elif held:button(0);held=False
finally:
    if held:button(0)
    X.XCloseDisplay(d)
