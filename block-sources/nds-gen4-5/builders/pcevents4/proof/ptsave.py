import struct

LAYOUTS = {
    'PT': dict(foot=0x14, gen=0xCF2C, loc=0x1280, mg=0xB4C0, party=0x98),
    'HG': dict(foot=0x10, gen=0xF628, loc=0x1234, mg=0x9D3C, party=0x90),
    'DP': dict(foot=0x14, gen=0xC100, loc=0x1238, mg=0xA6D0, party=0x90, pgt=0x12C, mark=0x100),
}
L = dict(LAYOUTS['PT'])


def use(game):
    L.clear()
    L.update(LAYOUTS[game])


def crc16(b):
    c = 0xFFFF
    for x in b:
        c ^= x << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return c


def slot(d):
    gen = L['gen']
    best = None
    for base in (0, 0x40000):
        g = d[base:base + gen]
        if struct.unpack_from('<I', g, gen - 8)[0] != 0x20060623:
            continue
        if crc16(g[:gen - L['foot']]) != struct.unpack_from('<H', g, gen - 2)[0]:
            continue
        n = struct.unpack_from('<I', g, gen - 0x10)[0]
        if best is None or n > best[1]:
            best = (base, n)
    return best[0]


def fix(d, base):
    gen = L['gen']
    struct.pack_into('<H', d, base + gen - 2, crc16(d[base:base + gen - L['foot']]))


def player_obj(d, base):
    o = d.find(bytes.fromhex('31e40020'), base, base + L['gen'])
    if o < 0 or d[o + 8] != 0xFF:
        raise SystemExit('player object not found in the save')
    return o


def place(d, map_id, x, z, face=0):
    d = bytearray(d)
    base = slot(d)
    struct.pack_into('<iiiii', d, base + L['loc'], map_id, -1, x, z, face)
    p = player_obj(d, base)
    struct.pack_into('<hhhhhh', d, p + 0x20, x, 0, z, x, 0, z)
    fix(d, base)
    return bytes(d)


def set_received(d, ids):
    d = bytearray(d)
    base = slot(d)
    for i in ids:
        d[base + L['mg'] + (i >> 3)] |= 1 << (i & 7)
    fix(d, base)
    return bytes(d)


def received(d):
    base = slot(d)
    m = d[base + L['mg']:base + L['mg'] + 256]
    return {i for i in range(2048) if m[i >> 3] >> (i & 7) & 1}


def pgt_slot0(d):
    base = slot(d)
    o = base + L['mg'] + L.get('pgt', 256)
    return d[o:o + 260]


def clear_pgts(d):
    d = bytearray(d)
    base = slot(d)
    for k in range(8):
        o = base + L['mg'] + L.get('pgt', 256) + 260 * k
        d[o:o + 4] = b'\0\0\0\0'
        if 'mark' in L:
            o = base + L['mg'] + L['mark'] + 4 * k
            d[o:o + 4] = b'\0\0\0\0'
    fix(d, base)
    return bytes(d)
