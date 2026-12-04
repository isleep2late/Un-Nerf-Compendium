import struct

def _keystream(i, n):
    key = (0x7C89 + i * 0x2983) & 0xFFFF
    out = []
    for _ in range(n):
        out.append(key)
        key = ((key << 3) | (key >> 13)) & 0xFFFF
    return out

def read_dat(b):
    sections, count, total, key0, sdo = struct.unpack_from('<HHIII', b, 0)
    rows = []
    for i in range(count):
        off, ln, attr = struct.unpack_from('<IHH', b, sdo + 4 + 8 * i)
        ks = _keystream(i, ln)
        chars = [struct.unpack_from('<H', b, sdo + off + 2 * k)[0] ^ ks[k] for k in range(ln)]
        rows.append((chars, attr))
    return {'hdr': (sections, count, total, key0, sdo), 'rows': rows, 'raw': b}

def write_dat(m, rows):
    sections, _, total, key0, sdo = m['hdr']
    head = bytearray(m['raw'][:sdo])
    count = len(rows)
    struct.pack_into('<HH', head, 0, sections, count)
    table = bytearray()
    text = bytearray()
    base = 4 + 8 * count
    for i, (chars, attr) in enumerate(rows):
        ks = _keystream(i, len(chars))
        off = base + len(text)
        table += struct.pack('<IHH', off, len(chars), attr)
        text += b''.join(struct.pack('<H', c ^ k) for c, k in zip(chars, ks))
        if len(text) % 4:
            text += b'\0' * (4 - len(text) % 4)
    sec = struct.pack('<I', len(table) + len(text) + 4) + table + text
    struct.pack_into('<I', head, 4, len(sec))
    return bytes(head) + sec

def read_tbl(b):
    assert b[:4] == b'AHTB'
    n = struct.unpack_from('<I', b, 4)[0]
    p = 8
    out = []
    for _ in range(n):
        h, l = struct.unpack_from('<QH', b, p)
        p += 10
        out.append((h, b[p:p + l - 1].decode()))
        p += l
    return out

def write_tbl(entries):
    out = bytearray(b'AHTB' + struct.pack('<I', len(entries)))
    for h, name in entries:
        nb = name.encode() + b'\0'
        out += struct.pack('<QH', h, len(nb)) + nb
    return bytes(out)

def fnv1a64(s):
    h = 0xcbf29ce484222645
    for c in s.encode():
        h ^= c
        h = (h * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return h
