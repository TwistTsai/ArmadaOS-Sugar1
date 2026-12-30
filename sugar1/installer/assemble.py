from pathlib import Path
import struct,subprocess,json
from install import sha_range,MIB
P=Path
def align(n):return (n+MIB-1)//MIB*MIB

def chs(lba):
    cyl, rem = divmod(lba, 255*63)
    if cyl > 1023:
        return bytes.fromhex('feffff')
    head, sector = divmod(rem, 63)
    return bytes((head, (sector+1) | ((cyl >> 8) << 6), cyl & 255))

slot=P('tree/usr/lib/sugar1-installer')
root_info=dict(line.split('=',1) for line in P('p3-result').read_text().splitlines())
items=[]
offset=0
for num,raw,src in [(16,'internal/p1.img','esp.zst'),(17,'internal/p2.img','boot.zst'),(18,'p3.img','root.zst')]:
    size=P(src).stat().st_size
    r=P(raw).stat().st_size if num!=18 else int(root_info['P3_SIZE'])
    items.append(dict(number=num,offset=offset,size=size,raw=r,sha256=sha_range(src,0,size),rawsha=sha_range(raw,0,r) if num!=18 else root_info['P3_SHA256']))
    offset=align(offset+size)
(slot/'payload.json').write_text(json.dumps(items,indent=2))
(slot/'install.py').write_bytes(P('install.py').read_bytes())
(slot/"layout.json").write_bytes(P("layout.json").read_bytes())
subprocess.run(['bash','boot.sh','sd'],check=True)
base=P('../sdroot/p3.img')
out=P('../../armada-sugar1-0.1.1-installer.img')
sd_size=base.stat().st_size
esp_size=P('sd/p1.img').stat().st_size
boot_size=P('sd/p2.img').stat().st_size
boot_start=MIB+esp_size
root_start=boot_start+boot_size
size=root_start+sd_size
assert size%512==0
assert not out.exists()
pos=align(size)
def dd(src,off,skip=0,count=None):
    cmd=['dd','if='+str(src),'of='+str(out),'bs=4M','iflag=skip_bytes,count_bytes','oflag=seek_bytes','skip='+str(skip),'seek='+str(off),'conv=notrunc,sparse','status=none']
    if count is not None: cmd+=['count='+str(count)]
    subprocess.run(cmd,check=True)
# Insert space for the boot partitions without copying the SD root on ext4.
inserted = subprocess.run(['fallocate', '--insert-range', '--offset', '0',
                           '--length', str(root_start), base]).returncode == 0
if inserted:
    base.rename(out)
with out.open('r+b' if inserted else 'xb') as f:
    header=bytearray(MIB)
    # Preserve the SD signature, active ESP and partition types used by OpenABL.
    header[440:444]=bytes.fromhex('e2745bf0')
    for index,(kind,start,length) in enumerate([
        (0x0c,MIB,esp_size), (0xda,boot_start,boot_size),
        (0xda,root_start,sd_size), (0xda,pos,offset),
    ]):
        assert start%512==length%512==0
        struct.pack_into('<B3sB3sII',header,446+16*index,
                         0x80 if index==0 else 0,chs(start//512),
                         kind,chs((start+length)//512-1),start//512,length//512)
    header[510:512]=bytes.fromhex('55aa')
    f.write(header)
    f.truncate(pos+offset)
dd('sd/p1.img',MIB)
dd('sd/p2.img',boot_start)
if not inserted:
    dd(base,root_start)
    base.unlink()
for i,name in zip(items,['esp.zst','boot.zst','root.zst']):
    dd(name,pos+i['offset'])
print('image',out.stat().st_size,flush=True)
