import json
from pathlib import Path
from install import *
dev=json.load(open('layout.json'))['blockdevices'][0]
parts=tuple(Partition(n,p['start']//8,p['start']//8+p['size']//4096,p['partlabel'],p['parttype'],p['partuuid']) for n,p in enumerate(dev['children'],1))
t=Table('/dev/sda',4096,6,dev['size']//4096-6,'00000000-0000-0000-0000-000000000000',parts)
p=sugar_plan(t)
print(p.script())
for a in p.create: print(a.name,(a.end-a.start)*4096/GIB)
print('Android size', (p.userdata_end-p.userdata.start)*4096/GIB)
for bad in (replace(t,device='/dev/sdb'),replace(t,sector_size=512),replace(t,parts=parts[:-1]),replace(t,parts=parts+p.create),replace(t,parts=parts[:-1]+(replace(parts[-1],start=0),))):
    try:sugar_plan(bad)
    except Error:pass
    else:raise AssertionError
print('geometry and refusal checks passed')
