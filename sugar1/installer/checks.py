from install import *
import struct, zlib, hashlib, os
for mode,tag,ruid in [('sd','8s','b400a0d4-c2e8-43a9-b5f6-6c0603b6bd4e'),('internal','8i',ROOT_UUID)]:
    esp=Path(mode)/'p1-root'
    k=(esp/'KERNEL').read_bytes()
    assert k[:8]==b'ANDROID!'
    args=k[64:576].split(b'\0')[0].decode()
    assert "video=DSI-1:d" not in args
    assert 's.r='+tag in args and 'root=UUID='+ruid in args
    entry=next((esp/'loader/entries').glob('*.conf'))
    fields=dict(line.split(' ',1) for line in entry.read_text().splitlines() if line)
    for opt in ['linux','initrd','devicetree','fdtdir']:
        assert (esp/fields[opt].lstrip('/')).exists()
    assert sorted(args.split())==sorted(fields['options'].split())
    kernel_size=struct.unpack_from('<I',k,8)[0]
    page=struct.unpack_from('<I',k,36)[0]
    kernel=zlib.decompress(k[page:page+kernel_size], wbits=31)
    assert kernel==(esp/fields['linux'].lstrip('/')).read_bytes()
    assert kernel==(Path(mode)/'p2-root'/fields['linux'].lstrip('/')).read_bytes()
    assert hashlib.sha256(kernel).hexdigest()==(Path(os.environ['PORT'])/'upstream/KERNEL_SHA256').read_text().strip()
    rd_size=struct.unpack_from('<I',k,16)[0]
    off=page+(kernel_size+page-1)//page*page
    assert k[off:off+rd_size]==(esp/fields['initrd'].lstrip('/')).read_bytes()
    assert (Path(mode)/'p2-root'/fields['initrd'].lstrip('/')).read_bytes()==k[off:off+rd_size]
    print(mode,'boot headers, initrd and DTB paths OK',len(args))
