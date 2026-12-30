set -euo pipefail
cd "$(dirname "$0")"
img=../../armada-sugar1-0.1.1-installer.img
export PATH=$TOOLS/zstd-root/usr/bin:$PATH
python3 -u - "$img" <<'PY'
from install import *
import struct
img=Path(sys.argv[1])
with img.open('rb') as f: header=f.read(512)
assert header[510:]==b'\x55\xaa'
parts=[tuple(x*512 for x in struct.unpack_from('<II',header,454+16*i)) for i in range(4)]
print(parts)
assert header[446]==128 and list(header[450:510:16])==[12,218,218,218]
assert parts[0]==(MIB,384*MIB) and parts[1]==(385*MIB,256*MIB)
sd=dict(line.split('=',1) for line in Path('../sdroot/p3-result').read_text().splitlines())
sd_size=int(sd['P3_SIZE'])
assert parts[2]==(641*MIB,sd_size) and sum(parts[-1])==img.stat().st_size
assert all(sum(a)<=b[0] for a,b in zip(parts,parts[1:]))
for (start,length),name in zip(parts,('sd/p1.img','sd/p2.img',None)):
    expected=sha_range(name,0,length) if name else sd['P3_SHA256']
    assert sha_range(img,start,length)==expected
    print('verified',start)
items=json.loads(Path('tree/usr/lib/sugar1-installer/payload.json').read_text())
for item in items:
    item['offset']+=parts[3][0]
    assert sha_range(img,item['offset'],item['size'])==item['sha256']
    p=subprocess.Popen(['dd','if='+str(img),'bs=4M','iflag=skip_bytes,count_bytes','skip='+str(item['offset']),'count='+str(item['size']),'status=none'],stdout=subprocess.PIPE)
    z=subprocess.Popen(['zstd','-dc'],stdin=p.stdout,stdout=subprocess.PIPE)
    p.stdout.close()
    h=hashlib.sha256()
    size=0
    while b:=z.stdout.read(4*MIB):
        h.update(b)
        size+=len(b)
    assert z.wait()==0 and p.wait()==0 and size==item['raw'] and h.hexdigest()==item['rawsha']
    print('verified compressed and raw',item['number'],size)
PY
(cd ../..; sha256sum armada-sugar1-0.1.1-installer.img > armada-sugar1-0.1.1-installer.img.sha256)
