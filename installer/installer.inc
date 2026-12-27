# R10: deploy prebuilt images, never the live SD's mutable deployment.
DIR=Path(__file__).resolve().parent
SOURCE='/dev/mmcblk0p4'
COMMIT='72af4ef40561ebe7484065b9627c5f9d47ca468574ae86db39b9b7722af46e3d'
ROOT_UUID='489b705f-8774-4a6b-8849-3d47fcbd6dd5'
BOOT_UUID='dde7948b-cd9a-4558-a82e-edc629b973be'
ESP_UUID='5831-5347'
def need(ok,reason):
    if not ok: raise Error(reason)
def sugar_plan(t):
    u,tail=t.layout()
    need(t.device=='/dev/sda' and t.sector_size==4096 and not tail and t.info()['mode']=='fresh','Expected unmodified 4Kn Android disk')
    need([p.name for p in t.parts]==['ssd','persist','misc','keystore','frp','SN','PSN','SXA','SXB','super','vbmeta_system_a','vbmeta_system_b','metadata','rawdump','userdata'],'Unexpected GPT')
    need(u.number==15 and u.start*4096==40460864*512 and (u.end-u.start)*4096==486660583424 and u.type=='1b81e7e6-f50d-419b-a739-2aeef8da3335','Unexpected userdata geometry')
    need(t.info()['android_min_gib']==8,'Unexpected Android minimum')
    p=Plan.make(t,58)
    need([x.number for x in p.create]==[16,17,18] and not p.remove and p.operation=='fresh','Unexpected partition plan')
    return p
def sha_range(dev,start,length):
    h=hashlib.sha256()
    with open(dev,'rb') as f:
        f.seek(start)
        while length:
            b=f.read(min(length,4*MIB))
            need(b,'Short read: '+str(dev))
            h.update(b)
            length-=len(b)
    return h.hexdigest()
def validate(src,items,plan):
    need(len(items)==3 and [i['number'] for i in items]==[16,17,18],'Bad manifest')
    for part,item in zip(plan.create,items):
        size=(part.end-part.start)*4096
        need(0<item['raw']<=size and (part.number==18 or size==item['raw']),'Invalid payload size')
        print('Verifying SD payload:',part.name,flush=True)
        need(sha_range(src,item['offset'],item['size'])==item['sha256'],'SD payload checksum mismatch')
def extract(src,item,path):
    run('bash','-eo','pipefail','-c',
        'dd if="$1" bs=4M iflag=skip_bytes,count_bytes skip="$2" count="$3" status=none | zstd -dc | dd of="$4" bs=4M iflag=fullblock conv=fsync status=progress',
        '_',src,item['offset'],item['size'],path)
    need(sha_range(path,0,item['raw'])==item['rawsha'],'Internal readback mismatch: '+str(path))
@contextmanager
def mounted(node):
    directory=Path(tempfile.mkdtemp(dir='/run'))
    run('mount',node,directory)
    try: yield directory
    finally:
        run('umount',directory)
        directory.rmdir()
def configure(target):
    deploy=target/'ostree/deploy/default/deploy'/(COMMIT+'.0')
    etc=deploy/'etc'
    need((etc/'systemd/system/sugar1-pad.service').is_file(),'Missing target deployment')
    (etc/'fstab').write_text(f'UUID={BOOT_UUID} /boot auto ro 0 0\nUUID={ESP_UUID} /boot/efi vfat umask=0077,shortname=winnt 0 2\n')
    mask=etc/'systemd/system/armada-bootimg-sync.service.d/openabl-updater.conf'
    mask.parent.mkdir(parents=True,exist_ok=True)
    if mask.is_symlink():mask.unlink()
    mask.symlink_to('/dev/null')
def install(plan,items):
    dev=plan.table.device
    backup=Path('/boot/efi/SUGAR1-R10-backup')
    backup.mkdir(exist_ok=True)
    need(not (backup/'gpt.bin').exists(),'GPT backup already exists. Inspect previous attempt before continuing.')
    run('sgdisk','--backup='+str(backup/'gpt.bin'),dev)
    need((backup/'gpt.bin').stat().st_size>0,'GPT backup failed')
    (backup/'before.sfdisk').write_text(output('sfdisk','--dump',dev)+'\n')
    (backup/'plan.sfdisk').write_text(plan.script())
    os.sync()
    refuse_boot_disk(dev)
    require_idle(plan)
    need(read_table(dev)==plan.table,'Partition table changed')
    plan.write()
    run('partprobe',dev)
    run('udevadm','settle')
    plan.verify(read_table(dev))
    plan.verify_kernel()
    require_idle(replace(plan,remove=plan.create))
    for item in reversed(items):
        n=item['number']
        node=part_node(dev,n)
        print('Installing and checking',node,flush=True)
        extract(SOURCE,item,node)
        need(output('blkid','-p','-s','UUID','-o','value',node).upper()=={16:ESP_UUID,17:BOOT_UUID,18:ROOT_UUID}[n].upper(),'Filesystem UUID mismatch')
        if n==18:
            with mounted(node) as root:
                run('btrfs','filesystem','resize','max',root)
                configure(root)
                os.sync()
    # Only invalidate Android data after the new system has passed readback.
    run('dd','if=/dev/zero','of='+part_node(dev,15),'bs=1M','count=8','conv=fsync','status=none')
    os.sync()
    print('INSTALL COMPLETE. Power off. Remove SD. OpenABL: Linux / Internal. Volume Up: Android.',flush=True)
def main():
    need(os.geteuid()==0,'Run as root')
    need(Path('/sys/firmware/devicetree/base/model').read_bytes().rstrip(b'\0')==b'ONEXSUGAR Sugar 1','Wrong device')
    need('s.r=8s' in Path('/proc/cmdline').read_text().split(),'Boot R10 SD installer first')
    need(output('findmnt','-nro','SOURCE','/sysroot').split('[')[0]=='/dev/mmcblk0p3','Unexpected boot drive')
    need(output('findmnt','-nro','SOURCE','/boot/efi')=='/dev/mmcblk0p1','Unexpected ESP')
    for cmd in 'sgdisk sfdisk blockdev partprobe udevadm zstd mount umount findmnt lsblk btrfs blkid dd bash systemd-inhibit'.split():
        need(shutil.which(cmd),'Missing '+cmd)
    dev=discover_device()
    refuse_boot_disk(dev)
    need(int(output('blockdev','--getsize64',dev))==507376566272,'Wrong UFS size')
    plan=sugar_plan(read_table(dev))
    require_idle(plan)
    print(plan.script(),flush=True)
    print('ONEXSUGAR Sugar 1 | Android userdata: 58 GiB | ArmadaOS: %.2f GiB'%((plan.create[-1].end-plan.create[0].start)*4096/GIB))
    print('DANGER: installing ERASES ALL ANDROID USER DATA. Back up first. GPT backup does NOT restore Android data.')
    print('安装将恢复 Android 出厂设置，清空应用和个人数据。请先备份并连接电源。')
    items=json.loads((DIR/'payload.json').read_text())
    with open('/run/armada-installer.lock','w') as lock,inhibit_sleep():
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        validate(SOURCE,items,plan)
        if sys.argv[1:]==['check']: return
        need(sys.argv[1:]==['install'] and sys.stdin.isatty(),'Interactive terminal required')
        if input('Type ERASE ANDROID DATA to continue (Enter cancels): ')!='ERASE ANDROID DATA': return
        if input('Final confirmation: type INSTALL 58 (Enter cancels): ')!='INSTALL 58': return
        install(plan,items)
if __name__=='__main__':
    try: main()
    except (Exception,KeyboardInterrupt) as e:
        print('STOPPED:',repr(e),'If GPT was written, remain on the SD system and inspect the backup. Do not boot internal storage.',file=sys.stderr)
        sys.exit(1)
