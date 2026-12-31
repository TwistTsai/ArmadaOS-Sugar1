"""Assemble and read back a three-partition, SD-only Sugar 1 disk."""
import hashlib
import os
from pathlib import Path
import struct
import sys

mib = 1024 * 1024
out = Path(sys.argv[1])
tmp = out.with_suffix('.img.partial')
header = bytearray(512)
header[510:] = b'\x55\xaa'
parts = [(0x0c, Path('sd/p1.img')), (0xda, Path('sd/p2.img')), (0xda, Path('p3.img'))]


def chs(lba):
    cylinder, rem = divmod(lba, 255 * 63)
    if cylinder > 1023:
        return bytes.fromhex('feffff')
    head, sector = divmod(rem, 63)
    return bytes((head, sector + 1 | ((cylinder >> 8) << 6), cylinder & 255))


if out.exists():
    raise FileExistsError(out)
offset = mib
with tmp.open('wb') as disk:
    for i, (kind, path) in enumerate(parts):
        length = path.stat().st_size
        if not length or length % 512:
            raise ValueError(path)
        start, count = offset // 512, length // 512
        struct.pack_into('<B3sB3sII', header, 446 + 16*i, 128 if not i else 0,
                         chs(start), kind, chs(start + count - 1), start, count)
        disk.seek(offset)
        with path.open('rb') as src:
            while chunk := src.read(4*mib):
                if chunk.count(0) == len(chunk):
                    disk.seek(len(chunk), 1)
                else:
                    disk.write(chunk)
        offset += length
    disk.truncate(offset)
    disk.seek(0)
    disk.write(header)
    disk.flush()
    os.fsync(disk.fileno())

with tmp.open('rb') as disk:
    disk_header = disk.read(512)
    if disk_header != header:
        raise ValueError('MBR mismatch')
    for i, (_, path) in enumerate(parts):
        start, count = struct.unpack_from('<II', disk_header, 454 + 16*i)
        disk.seek(start * 512)
        remaining = count * 512
        with path.open('rb') as src:
            if remaining != path.stat().st_size:
                raise ValueError(path)
            while remaining:
                chunk = disk.read(min(4*mib, remaining))
                if not chunk or chunk != src.read(len(chunk)):
                    raise ValueError(path)
                remaining -= len(chunk)
        print('Verified', path, count * 512, flush=True)
    disk.seek(0)
    digest = hashlib.file_digest(disk, 'sha256').hexdigest()
tmp.rename(out)
out.with_suffix('.img.sha256').write_text(f'{digest}  {out.name}\n')
