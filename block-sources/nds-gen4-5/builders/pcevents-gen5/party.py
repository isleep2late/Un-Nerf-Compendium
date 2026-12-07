import struct


def dec(blk, seed):
    out = bytearray()
    for i in range(0, len(blk), 2):
        seed = (seed * 0x41C64E6D + 0x6073) & 0xffffffff
        out += struct.pack('<H', struct.unpack_from('<H', blk, i)[0] ^ (seed >> 16))
    return bytes(out)


ORDER = ['ABCD', 'ABDC', 'ACBD', 'ACDB', 'ADBC', 'ADCB', 'BACD', 'BADC', 'BCAD', 'BCDA', 'BDAC', 'BDCA',
         'CABD', 'CADB', 'CBAD', 'CBDA', 'CDAB', 'CDBA', 'DABC', 'DACB', 'DBAC', 'DBCA', 'DCAB', 'DCBA']


def species(pk):
    pid, _, chk = struct.unpack_from('<IHH', pk, 0)
    d = dec(pk[8:0x88], chk)
    if sum(struct.unpack('<64H', d)) & 0xffff != chk:
        return None
    o = ORDER[((pid >> 13) & 31) % 24]
    a = o.index('A')
    return struct.unpack_from('<H', d, a * 32)[0]


def find_party(ram, base):
    hits = []
    i = 0
    while True:
        i = ram.find(b'\x06\x00\x00\x00', i)
        if i < 0 or i + 8 + 6 * 0xDC > len(ram):
            break
        if i % 4 == 0 and ram[i + 4] in range(1, 7) and ram[i + 5:i + 8] == b'\0\0\0':
            n = ram[i + 4]
            sp = [species(ram[i + 8 + k * 0xDC:i + 8 + k * 0xDC + 0xDC]) for k in range(n)]
            if all(s for s in sp):
                hits.append((base + i, n, sp))
        i += 4
    return hits
