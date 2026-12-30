from pad_event import send_hidden
import os,struct,time,signal
from pathlib import Path
from gi.repository import Gio,GLib

def gain(level):
    for event in Path('/sys/class/input').glob('event*'):
        try:
            dev=event/'device'
            name=(dev/'name').read_text().strip()
            if name=='Microsoft X-Box 360 pad':
                if (dev/'id/vendor').read_text().strip()!='045e' or (dev/'id/product').read_text().strip()!='028e' or 'virtual' in str(dev.resolve()): continue
                if (dev/'phys').read_text().strip()!='usb-0001:01:00.0-1/input0': continue
                if not os.access('/dev/input/'+event.name,os.W_OK):
                    send_hidden((21,96,level))
                    continue
            elif name!='aw86927-haptics': continue
            strength = level
            if name=='aw86927-haptics' and level:
                pref=Path('/var/lib/armada/sugar1-hw/haptic')
                if pref.exists(): strength=level*int(pref.read_text())//100
            with open('/dev/input/'+event.name,'wb',buffering=0) as out:
                out.write(struct.pack('@llHHi',0,0,21,96,strength))
                print(name,'FF_GAIN',strength,flush=True)
        except OSError as e: print(e,flush=True)

bus=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
dest='org.freedesktop.login1'
path='/org/freedesktop/login1'
iface=dest+'.Manager'
def inhibit():
    result,fds=bus.call_with_unix_fd_list_sync(dest,path,iface,'Inhibit',GLib.Variant('(ssss)',('sleep','Sugar 1','Mute controller before USB suspend','delay')),None,Gio.DBusCallFlags.NONE,2000,None,None)
    return fds.get(result.unpack()[0])
def change(bus,sender,path,interface,member,args,data):
    global lock
    if args.unpack()[0]:
        try:
            gain(0)
            time.sleep(.16)
            gain(0)
            time.sleep(.08)
        finally:
            if lock is not None: os.close(lock)
            lock=None
    else:
        gain(65535)
        if lock is None: lock=inhibit()
        GLib.timeout_add(1800,restore)
def restore():
    if lock is not None: gain(65535)
    return False
loop=GLib.MainLoop()
bus.signal_subscribe(dest,iface,'PrepareForSleep',path,None,Gio.DBusSignalFlags.NONE,change,None)
lock=inhibit()
signal.signal(signal.SIGTERM,lambda *_:loop.quit())
try: loop.run()
finally:
    if lock is None: gain(65535)
