#!/usr/bin/python3
"""Sugar 1 GPIO66 -> OGC gamescope_control v7 rotate_display."""
import os, socket, struct, time
from pathlib import Path
from contextlib import closing
RUNTIME=Path(os.getenv('XDG_RUNTIME_DIR','/run/user/1000'))
HALL=Path('/sys/bus/platform/devices/gamepad_upgrade/gamepad_status')
def u(*values):
    return struct.pack('='+'I'*len(values),*values)
def msg(obj,opcode,body):
    return u(obj,((len(body)+8)<<16)|opcode)+body
def take(sock,n):
    buf=bytearray()
    while len(buf)<n:
        data=sock.recv(n-len(buf))
        if not data: raise ConnectionError('Wayland disconnected')
        buf.extend(data)
    return buf
def replies(sock,callback):
    while True:
        obj,h=struct.unpack('=II',take(sock,8))
        size=h>>16
        if size<8 or size%4: raise ValueError('bad message')
        body=take(sock,size-8)
        op=h&65535
        if obj==1 and op==0: raise ValueError('Wayland error '+str(body[:180]))
        if obj==callback and op==0: return
        yield obj,op,body
def rotate(path,side):
    with closing(socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)) as s:
        s.settimeout(2)
        s.connect(str(path))
        s.sendall(msg(1,1,u(2))+msg(1,0,u(3)))
        global_id=None
        name=b'gamescope_control\0'
        for obj,op,b in replies(s,3):
            if obj==2 and op==0:
                ident,n=struct.unpack_from('=II',b)
                if b[8:8+n]==name and struct.unpack_from('=I',b,len(b)-4)[0]>=7:
                    global_id=ident
        if global_id is None: raise ValueError('gamescope_control v7 missing')
        bind=u(global_id,len(name))+name.ljust((len(name)+3)&~3,b'\0')+u(7,4)
        s.sendall(msg(2,0,bind)+msg(4,8,u({'left':2,'right':3}[side],1))+msg(1,0,u(5)))
        list(replies(s,5))
def main():
    applied={}; retry={}; previous=None
    while True:
        time.sleep(.18)
        try: value=HALL.read_text().strip()
        except OSError: continue
        if value!=previous:
            previous=value
            continue
        if value not in ('0','1'): continue
        side=('left','right')[int(value)]
        for target in ('gamescope-primary','gamescope-secondary'):
            sock=RUNTIME/target
            try:
                st=sock.stat()
            except OSError:
                applied.pop(target,None)
                continue
            key=(st.st_ino,st.st_ctime_ns,side)
            if applied.get(target)==key or time.monotonic()<retry.get(target,0): continue
            try:
                rotate(sock,side)
                applied[target]=key
                print(target,side,'acknowledged',flush=True)
            except (OSError,ValueError,struct.error) as e:
                print(target,str(e),flush=True)
                retry[target]=time.monotonic()+5
if __name__=='__main__': main()
