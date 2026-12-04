import sys, struct, lz4.block, hashlib
def load(path):
    d = open(path,'rb').read()
    assert d[:4] == b'NSO0'
    flags = struct.unpack_from('<I', d, 0xC)[0]
    segs = []
    for i, off in enumerate((0x10, 0x20, 0x30)):
        foff, moff, size = struct.unpack_from('<III', d, off)
        csize = struct.unpack_from('<I', d, 0x60 + 4*i)[0]
        raw = d[foff:foff+csize]
        if flags & (1 << i):
            raw = lz4.block.decompress(raw, uncompressed_size=size)
        segs.append((moff, size, raw))
    bss = struct.unpack_from('<I', d, 0x3C)[0]
    end = max(m+s for m,s,_ in segs)
    img = bytearray(end)
    for m, s, r in segs:
        img[m:m+s] = r
    bid = d[0x40:0x60]
    return img, segs, bid
if __name__ == '__main__':
    img, segs, bid = load(sys.argv[1])
    open(sys.argv[2],'wb').write(img)
    print(bid.hex().upper(), [(hex(m),hex(s)) for m,s,_ in segs], hashlib.sha1(img).hexdigest())
