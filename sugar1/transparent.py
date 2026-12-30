import struct, sys
from pathlib import Path
p=Path.home()/'.local/share/icons/SugarInvisible'
c=p/'cursors'
c.mkdir(parents=True,exist_ok=True)
(p/'index.theme').write_text('[Icon Theme]\nName=SugarInvisible\nComment=Transparent cursor for Sugar secondary display\n')
data=struct.pack('<4s15I',b'Xcur',16,65536,1,0xfffd0002,24,28,36,0xfffd0002,24,1,1,1,0,0,0)+bytes(4)
for f in (Path(sys.argv[1]) / 'usr/share/icons').glob('*/cursors/*'):
 if f.name not in ('.','..'):(c/f.name).write_bytes(data)
(c/'left_ptr').write_bytes(data)
alias=Path.home()/'.icons/SugarInvisible'
alias.parent.mkdir(exist_ok=True)
if not alias.exists() and not alias.is_symlink():alias.symlink_to('../.local/share/icons/SugarInvisible',target_is_directory=True)
