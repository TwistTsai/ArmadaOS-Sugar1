import os, select, struct, time, signal
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"sugar1"))
from pad_event import send_hidden
EV=struct.Struct('llHHi')
STATE=Path.home()/'.local/state/sugar1-heart/key'
CODES=(187,190)
GUIDE=316
def devices():
    src=[]; pad=None; touch=None
    for e in Path('/sys/class/input').glob('event*'):
        d=e/'device'
        try:
            def read(k): return (d/k).read_text().strip()
            vidpid=read('id/vendor'),read('id/product')
            phys=read('phys')
            dev='/dev/input/'+e.name
            if vidpid==('1a86','fe00') and phys.startswith('usb-0001:01:00.0-2/'):
                keys=sum(int(x,16)<<(64*i) for i,x in enumerate(reversed(read('capabilities/key').split())))
                if any(keys>>k&1 for k in CODES): src.append(dev)
            if vidpid==('045e','028e') and phys=='usb-0001:01:00.0-1/input0':
                if sum(int(x,16)<<(64*i) for i,x in enumerate(reversed(read('capabilities/key').split())))>>GUIDE&1: pad=dev
            if 'CST3548' in read('name'): touch=dev
        except (OSError,ValueError): pass
    return src,pad,touch
class Learn:
    def __init__(self,path):
        self.path=path
        self.code=int(path.read_text()) if path.exists() else None
        self.taps=[]
    def press(self,k,t):
        if k not in CODES: return False
        if self.code is None:
            self.taps=[x for x in self.taps if x[0]==k and t-x[1]<=2.5]+[(k,t)]
            print('candidate',k,'count',len(self.taps))
            if len(self.taps)<3: return False
            temp=self.path.with_suffix('.tmp')
            temp.write_text(str(k)+'\n')
            temp.replace(self.path)
            self.code=k
            print('mapped',k,'to BTN_MODE')
        return self.code==k
def send(fd,v,key=GUIDE):
    if fd is None: return send_hidden((1,key,v))
    os.write(fd,EV.pack(0,0,1,key,v)+EV.pack(0,0,0,0,0))
def main():
    signal.signal(signal.SIGTERM,lambda *_:exit(0))
    learn=Learn(STATE)
    print('saved key',learn.code)
    while True:
        src,pad,touch=devices()
        if not src or not pad:
            time.sleep(.15); continue
        fds={}; out=None; held=False
        try:
            try: out=os.open(pad,os.O_RDWR|os.O_NONBLOCK)
            except PermissionError: out=None
            for dev in src+([pad] if out is not None else [])+([touch] if touch else []):
                fds[os.open(dev,os.O_RDONLY|os.O_NONBLOCK)]=dev
            print('ready',src,pad,touch)
            seen=set()
            while True:
                for fd in select.select(list(fds),[],[],2)[0]:
                    data=os.read(fd,EV.size*64)
                    if not data: raise OSError('disconnected')
                    for _,_,typ,k,v in EV.iter_unpack(data):
                        dev=fds[fd]
                        if dev==pad or dev==touch:
                            if typ in (1,3) and (dev,typ,k) not in seen:
                                print('input',dev,typ,k)
                                seen.add((dev,typ,k))
                            continue
                        if typ!=1 or k not in CODES: continue
                        if k==187 and learn.code==190:
                            if v in (0,1): send(out,v,167)
                            continue
                        if v==1 and not held and learn.press(k,time.monotonic()):
                            send(out,1); held=True; print('Guide down')
                        elif v==0 and held and learn.code==k:
                            send(out,0); held=False; print('Guide up')
        except OSError as exc:
            print('reconnect',exc)
        finally:
            if held:
                try: send(out,0)
                except OSError: pass
            for fd in fds: os.close(fd)
            if out is not None: os.close(out)
        time.sleep(.15)
if __name__=='__main__': main()
