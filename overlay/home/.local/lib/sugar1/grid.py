from pathlib import Path
import shutil,os
root=Path.home()/'.steam/steam/steamui'
p=root/'chunk~5ad53110ba.js'
old=b'function f7(e,t){return e<=853||t<=500?1:e>=1280?3:2}'
new=b'function f7(e,t){return e<=520||t<=255?1:e>=1750?3:2}'
if p.exists():
    data=p.read_bytes()
    if data.count(old)==1:
        backup=Path.home()/'.local/state/sugar1-grid'
        backup.mkdir(parents=True,exist_ok=True)
        if not (backup/p.name).exists():shutil.copy2(p,backup/p.name)
        tmp=p.with_suffix('.r9tmp')
        tmp.write_bytes(data.replace(old,new))
        shutil.copymode(p,tmp)
        os.replace(tmp,p)
        print('Sugar grid updated')
    else:print('Sugar grid already applied' if new in data else 'Skip changed Steam build')
