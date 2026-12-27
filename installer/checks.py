from install import *
import tempfile,struct
for mode,tag,ruid in [('sd','8s','b400a0d4-c2e8-43a9-b5f6-6c0603b6bd4e'),('internal','8i',ROOT_UUID)]:
    esp=Path(mode)/'p1-root'
    k=(esp/'KERNEL').read_bytes()
    assert k[:8]==b'ANDROID!'
    args=k[64:576].split(b'\0')[0].decode()
    assert 's.r='+tag in args and 'root=UUID='+ruid in args
    entry=next((esp/'loader/entries').glob('*.conf'))
    fields=dict(line.split(' ',1) for line in entry.read_text().splitlines() if line)
    for opt in ['linux','initrd','devicetree','fdtdir']:
        assert (esp/fields[opt].lstrip('/')).exists()
    assert sorted(args.split())==sorted(fields['options'].split())
    kernel_size=struct.unpack_from('<I',k,8)[0]
    rd_size=struct.unpack_from('<I',k,16)[0]
    page=struct.unpack_from('<I',k,36)[0]
    off=page+(kernel_size+page-1)//page*page
    assert k[off:off+rd_size]==(esp/fields['initrd'].lstrip('/')).read_bytes()
    assert (Path(mode)/'p2-root'/fields['initrd'].lstrip('/')).read_bytes()==k[off:off+rd_size]
    print(mode,'boot headers, initrd and DTB paths OK',len(args))
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td)
    eg=tmp/'ostree/deploy/default/deploy'/(COMMIT+'.0')/'etc'
    (eg/'systemd/system').mkdir(parents=True)
    (eg/'systemd/system/sugar1-pad.service').touch()
    configure(tmp)
    assert BOOT_UUID in (eg/'fstab').read_text() and ESP_UUID in (eg/'fstab').read_text()
    assert (eg/'systemd/system/armada-bootimg-sync.service.d/openabl-updater.conf').resolve()==Path('/dev/null')
    print('target fstab and ABL mask OK')
