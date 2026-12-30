# Sugar 1: deploy prebuilt images, never the live SD's mutable deployment.
DIR=Path(__file__).resolve().parent
SOURCE='/dev/mmcblk0p4'
COMMIT='72af4ef40561ebe7484065b9627c5f9d47ca468574ae86db39b9b7722af46e3d'
ROOT_UUID='489b705f-8774-4a6b-8849-3d47fcbd6dd5'
BOOT_UUID='dde7948b-cd9a-4558-a82e-edc629b973be'
ESP_UUID='5831-5347'
def need(ok,reason):
    if not ok: raise Error(reason)
FILESYSTEMS = {
    16: ('vfat', 'ARMADA', ESP_UUID),
    17: ('ext4', 'boot', BOOT_UUID),
    18: ('btrfs', 'root', ROOT_UUID),
}

DEFAULT_ANDROID_GIB = 58

def android_size(userdata, end):
    return (end * 4096 - align_up(userdata.start * 4096)) // GIB

def sugar_plan(t, android_gib=None):
    need(t.device == '/dev/sda' and t.sector_size == 4096, 'Expected Sugar 1 4Kn UFS')
    need(not set(t.unused).intersection(range(1,19)) or len(t.parts)==15, "Conflicting partition entries")
    need(len(t.parts) in (15,18), 'Expected stock GPT or exactly three ArmadaOS partitions')
    stock = json.loads((DIR/'layout.json').read_text())['blockdevices'][0]['children']
    for n,(actual,ref) in enumerate(zip(t.parts,stock),1):
        need(actual.number == n and actual.name == ref['partlabel'] and actual.type == ref['parttype']
             and actual.start*4096 == ref["start"]*512, f'Unexpected GPT entry sda{n}')
        if n < 15:
            need((actual.end-actual.start)*4096 == ref['size'], f'Unexpected size sda{n}')
    u,tail=t.layout()
    original_end = u.start + stock[14]['size']//4096
    original = replace(u, end=original_end)
    need(original_end<=t.last+1 and t.entry_count>=18, 'Invalid GPT bounds')
    stock_table = replace(t,parts=t.parts[:14]+(original,))
    if len(t.parts)==15:
        expected = Plan.make(stock_table, DEFAULT_ANDROID_GIB if android_gib is None else android_gib)
        need(not tail and u==original and expected.operation=='fresh','Unexpected Android userdata geometry')
        return expected
    need(android_gib is None, 'REINSTALL cannot resize Android')
    expected = Plan.make(stock_table, android_size(u, u.end))
    need(tail==t.parts[15:] and u.end==expected.userdata_end, 'Unsupported userdata or partition order')
    for actual,ref in zip(tail,expected.create):
        need(replace(actual,uuid='',attrs='')==ref, f'Unexpected ArmadaOS partition sda{ref.number}')
    # Only reuse exact existing targets. Never pass an occupied disk to Plan.make.
    return Plan(t,'reinstall',u,u.end,(),tail)

def check_filesystem(node,n):
    fields=dict(line.split('=',1) for line in output('blkid','-p','-o','export',node).splitlines() if '=' in line)
    actual=(fields.get('TYPE'),fields.get('LABEL'),fields.get('UUID','').lower())
    kind,label,uuid=FILESYSTEMS[n]
    need(actual==(kind,label,uuid.lower()), f'Unexpected filesystem, label or UUID on {node}')

def check_targets(plan,identify=False):
    plan.verify_kernel()
    require_idle(replace(plan,remove=plan.create))
    for part in plan.create:
        node=part_node(plan.table.device,part.number)
        # Btrfs mounts can use anonymous major/minor numbers in mountinfo.
        need(not output('lsblk','-dnro','MOUNTPOINTS',node), f'{node} is mounted')
        if identify:
            check_filesystem(node,part.number)

def check_plan(plan):
    dev=plan.table.device
    refuse_boot_disk(dev)
    need(read_table(dev)==plan.table, 'Partition table changed')
    if plan.operation=='reinstall':
        check_targets(plan,identify=True)
    else:
        need(plan.operation=='fresh','Unknown operation')
        require_idle(plan)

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
def prepare_fresh(plan):
    need(plan.operation=='fresh','Fresh partitioning only')
    dev=plan.table.device
    backup=Path('/boot/efi/SUGAR1-backup')
    backup.mkdir(exist_ok=True)
    need(not (backup/'gpt.bin').exists(),'GPT backup already exists. Inspect previous attempt before continuing.')
    run('sgdisk','--backup='+str(backup/'gpt.bin'),dev)
    need((backup/'gpt.bin').stat().st_size>0,'GPT backup failed')
    (backup/'before.sfdisk').write_text(output('sfdisk','--dump',dev)+'\n')
    (backup/'plan.sfdisk').write_text(plan.script())
    os.sync()
    check_plan(plan)
    plan.write()
    run('partprobe',dev)
    run('udevadm','settle')
    plan.verify(read_table(dev))
    check_targets(plan)

def deploy(plan,items):
    dev=plan.table.device
    need([i['number'] for i in items]==[16,17,18],'Unexpected targets')
    for item in reversed(items):
        n=item['number']
        node=part_node(dev,n)
        if plan.operation=='reinstall':
            need(read_table(dev)==plan.table,'GPT changed during reinstall')
            check_targets(plan)
            check_filesystem(node,n)
        print('Installing and checking',node,flush=True)
        extract(SOURCE,item,node)
        check_filesystem(node,n)
        if n==18:
            with mounted(node) as root:
                run('btrfs','filesystem','resize','max',root)
                configure(root)
                os.sync()
            run('udevadm','settle')

def install(plan,items):
    size = android_size(plan.userdata, plan.userdata_end) if plan.operation == 'fresh' else None
    need(plan==sugar_plan(plan.table, size),'Unexpected installation plan')
    check_plan(plan)
    if plan.operation=='fresh':
        prepare_fresh(plan)
        deploy(plan,items)
        run('dd','if=/dev/zero','of='+part_node(plan.table.device,15),'bs=1M','count=8','conv=fsync','status=none')
    elif plan.operation=='reinstall':
        deploy(plan,items)
        need(read_table(plan.table.device)==plan.table,'GPT changed during reinstall')
        print('REINSTALL COMPLETE. GPT unchanged. Android partitions preserved.')
    else:
        raise Error('Unknown operation')
    os.sync()
    print('INSTALL COMPLETE. Power off. Remove SD. OpenABL: Linux / Internal. Volume Up: Android.',flush=True)

def confirm(plan,command):
    if command=='check':
        print('CHECK OK. No partitions written.')
        return False
    reinstall=plan.operation=='reinstall'
    expected='reinstall' if reinstall else 'install'
    need(command==expected, 'Layout mismatch. Use '+('REINSTALL for existing ArmadaOS' if reinstall else 'SETUP for stock Android'))
    need(sys.stdin.isatty(),'Interactive terminal required')
    phrases=('ERASE ARMADAOS','REINSTALL 16-18') if reinstall else ('ERASE ANDROID DATA',f'INSTALL {android_size(plan.userdata, plan.userdata_end)}')
    return all(input(f'Type {p} to confirm (Enter cancels): ')==p for p in phrases)

def choose_layout(plan, command):
    if plan.operation != 'fresh':
        return plan
    limits = plan.table.info()
    low, high = limits['android_min_gib'], limits['android_max_gib']
    print(f'Android userdata 可选 {low}–{high} GiB。扣除启动分区后，其余空间分配给 ArmadaOS。')
    if command == 'install':
        need(sys.stdin.isatty(), 'Interactive terminal required')
        while True:
            text = input(f'Android userdata 大小，单位 GiB，回车默认 {DEFAULT_ANDROID_GIB}：').strip()
            if not text:
                break
            if re.fullmatch(r'[0-9]{1,3}', text) and low <= int(text) <= high:
                plan = sugar_plan(plan.table, int(text))
                break
            print(f'请输入 {low}–{high} 之间的整数。')
    else:
        print('以下为默认分区预览。SETUP 时可重新选择。')
    return plan

def main():
    need(os.geteuid()==0,'Run as root')
    need(Path('/sys/firmware/devicetree/base/model').read_bytes().rstrip(b'\0')==b'ONEXSUGAR Sugar 1','Wrong device')
    need('s.r=8s' in Path('/proc/cmdline').read_text().split(),'Boot 0.1.1 SD installer first')
    need(output('findmnt','-nro','SOURCE','/sysroot').split('[')[0]=='/dev/mmcblk0p3','Unexpected boot drive')
    need(output('findmnt','-nro','SOURCE','/boot/efi')=='/dev/mmcblk0p1','Unexpected ESP')
    for cmd in 'sgdisk sfdisk blockdev partprobe udevadm zstd mount umount findmnt lsblk btrfs blkid dd bash systemd-inhibit'.split():
        need(shutil.which(cmd),'Missing '+cmd)
    dev=discover_device()
    refuse_boot_disk(dev)
    need(int(output('blockdev','--getsize64',dev))==507376566272,'Wrong UFS size')
    need(len(sys.argv)==2 and sys.argv[1] in ('check','install','reinstall'), 'Expected one command')
    plan=choose_layout(sugar_plan(read_table(dev)), sys.argv[1])
    check_plan(plan)
    if plan.operation=='reinstall':
        print('REINSTALL | 已识别 ArmadaOS，保留 GPT 与 Android sda1–15。')
        print('重装会清空 ArmadaOS，含游戏、存档、用户文件和配置。请先备份。')
    else:
        print(plan.script(),flush=True)
        print('SETUP | 首次安装将清空 Android 用户数据。请先备份。')
    print('Android userdata:', android_size(plan.userdata, plan.userdata_end), 'GiB')
    for part in plan.create:
        print(part_node(dev,part.number),part.name,'%.2f GiB'%((part.end-part.start)*4096/GIB))
    items=json.loads((DIR/'payload.json').read_text())
    with open('/run/armada-installer.lock','w') as lock,inhibit_sleep():
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        validate(SOURCE,items,plan)
        if confirm(plan,sys.argv[1]):
            install(plan,items)
if __name__=='__main__':
    try: main()
    except (Exception,KeyboardInterrupt) as e:
        print('STOPPED:',repr(e),'If interrupted during writing, stay on SD and inspect the installation log before rebooting.',file=sys.stderr)
        sys.exit(1)
