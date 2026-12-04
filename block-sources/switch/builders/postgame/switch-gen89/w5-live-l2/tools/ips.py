"""IPS32 read/write helpers (Atmosphere: offsets are image offset + 0x100 NSO header)."""
import struct
def read(path):
    d = open(path, 'rb').read(); assert d[:5] == b'IPS32', path
    p = 5; out = []
    while d[p:p+4] != b'EEOF':
        off = struct.unpack('>I', d[p:p+4])[0]; n = struct.unpack('>H', d[p+4:p+6])[0]; p += 6
        if n == 0:
            rl = struct.unpack('>H', d[p:p+2])[0]; out.append((off - 0x100, d[p+2:p+3] * rl)); p += 3
        else:
            out.append((off - 0x100, d[p:p+n])); p += n
    return out
def write(path, rows):
    b = bytearray(b'IPS32')
    for off, data in sorted(rows):
        for k in range(0, len(data), 0xFFFF):
            ch = data[k:k+0xFFFF]
            b += struct.pack('>IH', off + k + 0x100, len(ch)) + ch
    b += b'EEOF'; open(path, 'wb').write(bytes(b))
def apply(img, rows):
    img = bytearray(img)
    for off, data in rows: img[off:off+len(data)] = data
    return img
