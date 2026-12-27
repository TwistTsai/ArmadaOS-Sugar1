import struct
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'overlay/home/.local/lib/sugar1'))
from touch import Contacts, coords

def decode(data):
    while data:
        obj, op, length = struct.unpack_from('IHH', data)
        assert obj == 4 and 8 <= length <= len(data)
        yield (op, *struct.unpack_from('I'*((length-8)//4), data, 8))
        data = data[length:]

bounds = (620, 540)
assert coords(1079, 0, '1', bounds) == coords(0, 1239, '0', bounds) == (0, 0)
assert coords(0, 1239, '1', bounds) == (1239*128, 1079*128)
c = Contacts()
def frame(*events):
    for key, value in events:
        c.event(3, key, value)
    return list(decode(c.frame('1', bounds)))
assert frame((57, 40), (53, 1079), (54, 0)) == [(4, 0, 0, 0), (8,)]
assert frame((54, 4), (47, 1), (57, 50), (53, 879), (54, 100)) == [(5, 0, 512, 0), (4, 1, 12800, 25600), (8,)]
assert frame() == []
assert frame((57, -1)) == [(6, 1), (8,)]
c.event(1, 330, 0)
assert frame() == [(6, 0), (8,)]
print('Touch protocol checks passed')
