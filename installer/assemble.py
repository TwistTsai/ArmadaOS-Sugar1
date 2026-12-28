from pathlib import Path
import struct,sys,os,subprocess,json
from install import sha_range,MIB
P=Path
def align(n):return (n+MIB-1)//MIB*MIB
slot=P('tree/usr/lib/sugar1-r11')
items=[]
offset=0
for num,raw,src in [(16,'internal/p1.img','esp.zst'),(17,'internal/p2.img','boot.zst'),(18,'p3.img','root.zst')]:
    size=P(src).stat().st_size
    r=P(raw).stat().st_size
    items.append(dict(number=num,offset=offset,size=size,raw=r,sha256=sha_range(src,0,size),rawsha=sha_range(raw,0,r) if num!=18 else P('p3-result').read_text().split('P3_SHA256=')[1].split()[0]))
    offset=align(offset+size)
(slot/'payload.json').write_text(json.dumps(items,indent=2))
(slot/'install.py').write_bytes(P('install.py').read_bytes())
(slot/"layout.json").write_bytes(P("layout.json").read_bytes())
subprocess.run(['bash','boot.sh','sd'],check=True)
base=P('../../armada-sugar1-armadaos-20261227-r5b-full.img')
out=P('../../armada-sugar1-0.1-ufs58-installer.img')
native=P('../sdroot/p3.img')
if native.exists():
    base=native
    size=1281*MIB+base.stat().st_size
    assert size%512==0
else:
    size=base.stat().st_size
    assert size==19845349376
assert not out.exists()
pos=align(size)
def dd(src,off,skip=0,count=None):
    cmd=['dd','if='+str(src),'of='+str(out),'bs=4M','iflag=skip_bytes,count_bytes','oflag=seek_bytes','skip='+str(skip),'seek='+str(off),'conv=notrunc,sparse','status=none']
    if count is not None: cmd+=['count='+str(count)]
    subprocess.run(cmd,check=True)
with out.open('xb') as f:
    if base==native:
        header=bytearray(MIB)
        # Original disk signature, FAT32 ESP and boot entries, dynamic Btrfs extent.
        header[440:490]=bytes.fromhex('e2745bf00000802021000cfd3e3f000800000000180000fd3f3fda8907c20008180000001000008908c2dafeffff00082800')
        struct.pack_into('<I',header,490,base.stat().st_size//512)
        header[510:512]=b'\x55\xaa'
    else:
        with base.open('rb') as orig: header=bytearray(orig.read(MIB))
    assert header[510:512]==b'\x55\xaa' and not any(header[494:510])
    header[494:510]=struct.pack('<B3sB3sII',0,b'\xfe\xff\xff',0xda,b'\xfe\xff\xff',pos//512,offset//512)
    f.write(header)
    f.truncate(pos+offset)
dd('sd/p1.img',MIB)
dd('sd/p2.img',769*MIB)
dd(base,1281*MIB,0 if base==native else 1281*MIB)
for i,name in zip(items,['esp.zst','boot.zst','root.zst']):
    dd(name,pos+i['offset'])
print('image',out.stat().st_size,flush=True)
