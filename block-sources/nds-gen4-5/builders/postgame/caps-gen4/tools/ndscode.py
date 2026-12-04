import struct, hashlib
import ndspy.codeCompression as cc
import ndspy.fnt


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def file_range(d, fid):
    return struct.unpack_from("<2I", d, u32(d, 0x48) + 8 * fid)


def file_id(d, path):
    fnt, fntsz = u32(d, 0x40), u32(d, 0x44)
    return ndspy.fnt.load(bytes(d[fnt:fnt + fntsz])).idOf(path)


def arm9_info(d):
    off, ram, size = u32(d, 0x20), u32(d, 0x28), u32(d, 0x2C)
    packed = bytes(d[off:off + size])
    p = packed.find(bytes.fromhex("2106c0de"))
    compend = 0
    params = None
    for k in range(0, min(len(packed), 0x8000), 4):
        if packed[k:k + 8] == bytes.fromhex("2106c0dedec00621"):
            params = k - 0x1C
            break
    if params is not None:
        compend = u32(packed, params + 0x14)
    return off, ram, size, packed, params, compend


def load_arm9(d):
    off, ram, size, packed, params, compend = arm9_info(d)
    if compend:
        data = bytearray(cc.decompress(packed))
    else:
        data = bytearray(packed)
    return {"reg": "arm9", "ram": ram, "off": off, "packed": packed, "data": data, "compressed": bool(compend), "params": params}


def overlays(d):
    ovt, ovn = u32(d, 0x50), u32(d, 0x54) // 32
    return [struct.unpack_from("<8I", d, ovt + 32 * i) + (ovt + 32 * i,) for i in range(ovn)]


def load_overlay(d, oid):
    for oid2, ram, rsz, bss, s0, s1, fid, cw, entry in overlays(d):
        if oid2 == oid:
            s, e = file_range(d, fid)
            packed = bytes(d[s:e])
            comp = bool(cw & 0x01000000)
            data = bytearray(cc.decompress(packed)) if comp else bytearray(packed)
            return {"reg": "ov%d" % oid, "oid": oid, "ram": ram, "rsz": rsz, "fid": fid, "cw": cw, "entry": entry,
                    "off": s, "end": e, "packed": packed, "data": data, "compressed": comp}
    raise SystemExit("overlay %d not found" % oid)
