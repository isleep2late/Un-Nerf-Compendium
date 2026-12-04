import struct, sys

def fnv1a64(s):
    h = 0xcbf29ce484222645
    for c in s.encode():
        h ^= c
        h = (h * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return h

def read(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'AHTB'
    n = struct.unpack_from('<I', b, 4)[0]
    p = 8
    out = []
    for _ in range(n):
        h, l = struct.unpack_from('<QH', b, p)
        p += 10
        name = b[p:p + l - 1].decode()
        p += l
        out.append((h, name))
    return out

def signed(h):
    return h - (1 << 64) if h >> 63 else h

if __name__ == '__main__':
    for h, n in read(sys.argv[1]):
        print('%016x\t%d\t%s\t%s' % (h, signed(h), n, 'ok' if fnv1a64(n) == h else 'x'))
