"""fbtower.py - Sword/Shield battle_tower_poke_table.bin with every field stored (LIVE variant). UNTESTED DRAFT.

The LIVE hook rewrites a tower set in place in the loaded FlatBuffers buffer, which needs every field it writes to
be present (FlatBuffers leaves default-valued fields out: item 0, nature 0 = Hardy, form 0, ...). This rewrites the
POOL file's values into a buffer where each BattleTowerPoke table stores all 26 fields (one shared vtable).
Schema: pkNX FlatBuffers/SWSH/Schemas/BattleTowerPoke.fbs (bool fields 0,1,2,4,5,6; uint fields otherwise)."""
import struct

NF = 26
BOOLS = {0, 1, 2, 4, 5, 6}


def read(buf):
    u32 = lambda o: struct.unpack_from('<I', buf, o)[0]
    i32 = lambda o: struct.unpack_from('<i', buf, o)[0]
    u16 = lambda o: struct.unpack_from('<H', buf, o)[0]
    def field(t, k):
        vt = t - i32(t); vl = u16(vt); vo = 4 + 2 * k
        return t + u16(vt + vo) if vo + 2 <= vl and u16(vt + vo) else None
    root = u32(0)
    v = field(root, 0); v += u32(v); n = u32(v)
    out = []
    for e in range(n):
        p = v + 4 + 4 * e; t = p + u32(p)
        row = []
        for k in range(NF):
            f = field(t, k)
            row.append(0 if f is None else (buf[f] if k in BOOLS else u32(f)))
        out.append(row)
    return out


def write(rows):
    n = len(rows)
    b = bytearray()
    b += struct.pack('<I', 12)                     # root uoffset -> root table at 12
    b += struct.pack('<HHH', 6, 8, 4) + b'\0\0'    # root vtable at 4 (field 0 at +4), pad to 12
    b += struct.pack('<i', 12 - 4)                 # root table at 12: soffset to its vtable
    b += struct.pack('<I', 20 - 16)                # field 0 at 16: uoffset to the vector at 20
    vec = 20
    b += struct.pack('<I', n) + bytes(4 * n)
    vt = len(b)
    tsize = 4 + 4 * NF
    b += struct.pack('<HH', 4 + 2 * NF, tsize) + b''.join(struct.pack('<H', 4 + 4 * k) for k in range(NF))
    while len(b) % 4: b += b'\0'
    for e, row in enumerate(rows):
        t = len(b)
        struct.pack_into('<I', b, vec + 4 + 4 * e, t - (vec + 4 + 4 * e))
        b += struct.pack('<i', t - vt)
        for k in range(NF):
            b += struct.pack('<I', int(row[k]) & 0xFFFFFFFF if k not in BOOLS else (1 if row[k] else 0))
    return bytes(b)


if __name__ == '__main__':
    import sys
    src = open(sys.argv[1], 'rb').read()
    rows = read(src)
    out = write(rows)
    assert read(out) == rows
    open(sys.argv[2], 'wb').write(out)
    print(len(rows), 'sets', len(src), '->', len(out), 'bytes')
