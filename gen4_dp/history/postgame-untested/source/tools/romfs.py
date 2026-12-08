import struct


def u16(d, o):
    return struct.unpack_from('<H', d, o)[0]


def u32(d, o):
    return struct.unpack_from('<I', d, o)[0]


def crc16(data):
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def fnt_lookup(rom, path):
    fnt = u32(rom, 0x40)
    parts = path.strip('/').split('/')
    dir_id = 0xF000
    for i, name in enumerate(parts):
        ent = fnt + (dir_id & 0xFFF) * 8
        sub = fnt + u32(rom, ent)
        fid = u16(rom, ent + 4)
        p = sub
        found = None
        while True:
            t = rom[p]
            p += 1
            if t == 0:
                break
            ln = t & 0x7F
            nm = rom[p:p + ln].decode('ascii')
            p += ln
            if t & 0x80:
                sid = u16(rom, p)
                p += 2
                if nm == name and i < len(parts) - 1:
                    found = sid
                    break
            else:
                if nm == name and i == len(parts) - 1:
                    found = fid
                    break
                fid += 1
        if found is None:
            raise KeyError(path)
        dir_id = found
    return dir_id


def fat_entry(rom, fid):
    fat = u32(rom, 0x48)
    return u32(rom, fat + 8 * fid), u32(rom, fat + 8 * fid + 4)


def narc_unpack(n):
    assert n[:4] == b'NARC'
    hsz = u16(n, 0xC)
    p = hsz
    assert n[p:p + 4] == b'BTAF'
    btaf_sz = u32(n, p + 4)
    cnt = u16(n, p + 8)
    ents = [struct.unpack_from('<II', n, p + 12 + 8 * i) for i in range(cnt)]
    p += btaf_sz
    assert n[p:p + 4] == b'BTNF'
    btnf = n[p:p + u32(n, p + 4)]
    p += len(btnf)
    assert n[p:p + 4] == b'GMIF'
    img = p + 8
    files = [bytes(n[img + s:img + e]) for s, e in ents]
    return files, btnf, n[:hsz]


def narc_pack(files, btnf, head):
    data = bytearray()
    ents = []
    for f in files:
        s = len(data)
        data += f
        ents.append((s, len(data)))
        while len(data) % 4:
            data += b'\xff'
    btaf = bytearray(b'BTAF') + struct.pack('<IHH', 12 + 8 * len(files), len(files), 0)
    for s, e in ents:
        btaf += struct.pack('<II', s, e)
    gmif = bytearray(b'GMIF') + struct.pack('<I', 8 + len(data)) + data
    body = bytes(btaf) + bytes(btnf) + bytes(gmif)
    h = bytearray(head)
    struct.pack_into('<I', h, 8, len(h) + len(body))
    return bytes(h) + body


def replace_file(rom, fid, data, align=0x200):
    rom = bytearray(rom)
    start, end = fat_entry(rom, fid)
    fat = u32(rom, 0x48)
    if len(data) <= end - start:
        rom[start:start + len(data)] = data
        for k in range(start + len(data), end):
            rom[k] = 0xFF
        struct.pack_into('<II', rom, fat + 8 * fid, start, start + len(data))
        return bytes(rom), start
    used = u32(rom, 0x80)
    top = used
    fsz = u32(rom, 0x4C) // 8
    for i in range(fsz):
        s, e = struct.unpack_from('<II', rom, fat + 8 * i)
        top = max(top, e)
    new = (top + align - 1) // align * align
    if new + len(data) > len(rom):
        raise SystemExit('no room for the rebuilt file at the end of the ROM')
    rom[new:new + len(data)] = data
    for k in range(start, end):
        rom[k] = 0xFF
    struct.pack_into('<II', rom, fat + 8 * fid, new, new + len(data))
    newused = new + len(data)
    if newused > used:
        struct.pack_into('<I', rom, 0x80, newused)
        struct.pack_into('<H', rom, 0x15E, crc16(rom[0:0x15E]))
    return bytes(rom), new
