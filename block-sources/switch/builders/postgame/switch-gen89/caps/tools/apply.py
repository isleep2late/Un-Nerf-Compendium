import json, struct, hashlib
def rows(recdir, blocks):
    out = []
    for b in blocks:
        out += json.load(open(f'{recdir}/{b}.json'))['rows']
    return out
def apply(img, rws, check=True):
    img = bytearray(img)
    for r in rws:
        a = int(r['addr'], 16); ret = bytes.fromhex(r['retail']); new = bytes.fromhex(r['patched'])
        if check and bytes(img[a:a+len(ret)]) != ret:
            raise SystemExit(f'retail mismatch at {a:#x}')
        img[a:a+len(new)] = new
    return img
def ips32(rws):
    out = bytearray(b'IPS32')
    for r in sorted(rws, key=lambda r: int(r['addr'], 16)):
        a = int(r['addr'], 16) + 0x100; d = bytes.fromhex(r['patched'])
        for k in range(0, len(d), 0xFFFF):
            out += struct.pack('>IH', a + k, len(d[k:k+0xFFFF])) + d[k:k+0xFFFF]
    out += b'EEOF'
    return bytes(out)
def apply_ips32(img, data):
    img = bytearray(img); assert data[:5] == b'IPS32'; p = 5
    while data[p:p+4] != b'EEOF':
        off, n = struct.unpack_from('>IH', data, p); p += 6
        img[off-0x100:off-0x100+n] = data[p:p+n]; p += n
    return img
