import struct, sys, lz4.block

def load(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'NSO0'
    flags = struct.unpack_from('<I', b, 0xC)[0]
    segs = []
    for i in range(3):
        foff, moff, dsize = struct.unpack_from('<III', b, 0x10 + 0x10 * i)
        csize = struct.unpack_from('<I', b, 0x60 + 4 * i)[0]
        raw = b[foff:foff + csize]
        if flags & (1 << i):
            raw = lz4.block.decompress(raw, uncompressed_size=dsize)
        segs.append((moff, raw))
    size = max(m + len(r) for m, r in segs)
    img = bytearray(size)
    for m, r in segs:
        img[m:m + len(r)] = r
    return bytes(img)

if __name__ == '__main__':
    open(sys.argv[2], 'wb').write(load(sys.argv[1]))
