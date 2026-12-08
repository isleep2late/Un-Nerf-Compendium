import struct

def u16(d, o):
    return struct.unpack_from('<H', d, o)[0]

def u32(d, o):
    return struct.unpack_from('<I', d, o)[0]

def header(d):
    return dict(code=d[0xC:0x10].decode('latin1'), arm9_off=u32(d, 0x20), arm9_entry=u32(d, 0x24), arm9_ram=u32(d, 0x28),
                arm9_size=u32(d, 0x2C), fnt=u32(d, 0x40), fnt_size=u32(d, 0x44), fat=u32(d, 0x48), fat_size=u32(d, 0x4C),
                ovt9=u32(d, 0x50), ovt9_size=u32(d, 0x54))

def blz_decompress(src):
    src = bytes(src)
    hdr = u32(src, len(src) - 8)
    extra = u32(src, len(src) - 4)
    if extra == 0:
        return src
    enc_len = hdr & 0xFFFFFF
    hdr_len = hdr >> 24
    out_len = len(src) + extra
    buf = bytearray(src) + bytearray(extra)
    keep = len(src) - enc_len
    sp = len(src) - hdr_len
    dp = out_len
    while sp > keep:
        sp -= 1
        flags = buf[sp]
        for _ in range(8):
            if sp <= keep:
                break
            if flags & 0x80:
                sp -= 2
                v = buf[sp] | (buf[sp + 1] << 8)
                n = (v >> 12) + 3
                disp = (v & 0xFFF) + 3
                for _ in range(n):
                    dp -= 1
                    buf[dp] = buf[dp + disp]
            else:
                sp -= 1
                dp -= 1
                buf[dp] = buf[sp]
            flags = (flags << 1) & 0xFF
    return bytes(buf[:out_len])

def arm9_module_params(arm9, ram):
    i = arm9.find(bytes.fromhex('21 06 C0 DE DE C0 06 21'.replace(' ', '')))
    return i - 0x1C

def arm9_plain(d):
    h = header(d)
    a = d[h['arm9_off']:h['arm9_off'] + h['arm9_size']]
    mp = arm9_module_params(a, h['arm9_ram'])
    comp_end = u32(a, mp + 0x14)
    if comp_end == 0:
        return a, mp
    n = comp_end - h['arm9_ram']
    return blz_decompress(a[:n]) + a[n:], mp

def _lz_stream(r):
    n = len(r)
    out = bytearray()
    heads = {}
    i = 0
    flag_pos = -1
    bit = 0
    while i < n:
        if bit == 0:
            flag_pos = len(out)
            out.append(0)
            bit = 0x80
        best_len, best_d = 0, 0
        if i + 3 <= n:
            key = r[i:i + 3]
            cand = heads.get(key)
            if cand:
                lim = min(18, n - i)
                for j in reversed(cand[-48:]):
                    dist = i - j
                    if dist > 0x1002:
                        break
                    if dist < 3:
                        continue
                    k = 3
                    while k < lim and r[j + k] == r[i + k]:
                        k += 1
                    if k > best_len:
                        best_len, best_d = k, dist
                        if k == lim:
                            break
        if best_len >= 3:
            v = ((best_len - 3) << 12) | (best_d - 3)
            out.append(v >> 8)
            out.append(v & 0xFF)
            out[flag_pos] |= bit
            adv = best_len
        else:
            out.append(r[i])
            adv = 1
        for t in range(i, min(i + adv, n - 2)):
            heads.setdefault(r[t:t + 3], []).append(t)
        i += adv
        bit >>= 1
    return out

def blz_compress(data, min_keep=0x4000):
    data = bytes(data)
    keep = min_keep
    while True:
        tail = data[keep:]
        stream = _lz_stream(tail[::-1])
        comp = bytes(stream[::-1])
        pad = (-(keep + len(comp))) % 4
        hdr_len = 8 + pad
        enc_len = len(comp) + hdr_len
        total = keep + enc_len
        extra = len(data) - total
        blob = data[:keep] + comp + b'\xff' * pad + struct.pack('<II', enc_len | (hdr_len << 24), extra)
        if extra > 0 and _inplace_ok(blob) and blz_decompress(blob) == data:
            return blob
        keep += 0x1000
        if keep >= len(data):
            return data

def _inplace_ok(src):
    hdr = u32(src, len(src) - 8)
    extra = u32(src, len(src) - 4)
    enc_len = hdr & 0xFFFFFF
    hdr_len = hdr >> 24
    keep = len(src) - enc_len
    sp = len(src) - hdr_len
    dp = len(src) + extra
    buf = src
    while sp > keep:
        sp -= 1
        flags = buf[sp]
        for _ in range(8):
            if sp <= keep:
                break
            if flags & 0x80:
                sp -= 2
                dp -= ((buf[sp] | (buf[sp + 1] << 8)) >> 12) + 3
            else:
                sp -= 1
                dp -= 1
            if dp < sp:
                return False
            flags = (flags << 1) & 0xFF
    return True
