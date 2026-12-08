#!/usr/bin/env python3
import argparse, hashlib, json, os, struct, sys

import ndspy.codeCompression as cc
import ndspy.fnt

BLOCKS = [
    "LEVEL255",
    "EVTOTAL",
]

GAMES = {
    'ADAE': ('DP', 'Diamond (USA) Rev 5', 5),
    'APAE': ('DP', 'Pearl (USA) Rev 5', 5),
    'CPUE': ('PT', 'Platinum (USA) Un-Nerf Full rev 1', 1),
    'IPKE': ('HGSS', 'HeartGold (USA)', 0),
    'IPGE': ('HGSS', 'SoulSilver (USA)', 0),
}

SITES = {
    'DP': {
        "narc": 'poketool/personal/growtbl.narc',
        "sites": [
            ('LEVEL255', 'exp-cap-1', 'arm9', 0x020682B6, '6421', 'ff21', 'experience gain stops at the level-cap experience'),
            ('LEVEL255', 'exp-cap-2', 'arm9', 0x020682C6, '6421', 'ff21', 'experience gain stops at the level-cap experience'),
            ('LEVEL255', 'levelup-max', 'arm9', 0x0206911E, '6421', 'ff21', 'level-up check: experience cap'),
            ('LEVEL255', 'levelup-next', 'arm9', 0x0206913C, '642902d9', '002902d1', 'level-up check: next level'),
            ('LEVEL255', 'candy-check', 'arm9', 0x0208442A, '6428', 'ff28', 'Rare Candy usable below the cap'),
            ('LEVEL255', 'candy-apply', 'arm9', 0x02084976, '6428', 'ff28', 'Rare Candy applies below the cap'),
            ('LEVEL255', 'summary-info', 'arm9', 0x0207E028, '6428', 'ff28', 'summary: experience to next level'),
            ('LEVEL255', 'summary-data', 'arm9', 0x0207ACA2, '6429', 'ff29', 'summary: next-level experience'),
            ('LEVEL255', 'summary-bar', 'arm9', 0x0207B372, '6428', 'ff28', 'summary: experience bar'),
            ('LEVEL255', 'battle-exp', 'ov11', 0x0223A932, '6428', 'ff28', 'battle: experience given below the cap'),
            ('LEVEL255', 'healthbox-bar', 'ov11', 0x02257D6A, '6428', 'ff28', 'battle: experience bar'),
            ('LEVEL255', 'bparty-init', 'ov9', 0x0221334E, '6429', 'ff29', 'battle party screen: next-level experience'),
            ('LEVEL255', 'bparty-bar', 'ov9', 0x0221372A, '6429', 'ff29', 'battle party screen: experience bar'),
            ('LEVEL255', 'bparty-text', 'ov9', 0x022145C2, '6428', 'ff28', 'battle party screen: experience to next level'),
            ('LEVEL255', 'daycare', 'ov5', 0x021EC6B4, '6428', 'ff28', 'Day Care: experience below the cap'),
            ('LEVEL255', 'poketch-daycare', 'ov35', 0x02254FE0, '642f00d96427', 'ff2f00d9ff27', 'Poketch Day-Care Checker level display'),
            ('EVTOTAL', 'vitamin-check', 'arm9', 0x020847F4, 'fe010000', 'fa050000', 'vitamins: total check'),
            ('EVTOTAL', 'vitamin-apply', 'arm9', 0x02084FFC, 'fe010000', 'fa050000', 'vitamins: total clamp'),
            ('EVTOTAL', 'battle-evs', 'ov11', 0x0223B498, 'fe010000', 'fa050000', 'battle EV gain: total'),
            ('LEVEL255', 'growth-exp', 'arm9', 0x02068788, '70b5061c0d1c082e01dbb8f74bfa652d01ddb8f747fa652100208900aef7f8f8041c301c211cfff7ddffa8002558201caef72ef9281c70bd', '30b50d1c00f006f8a9004558aef740f9281c30bd30b5051c00208121c900aef7f7f8041c011c281cfff7dcff201c30bdc046c046c046c046', 'experience lookup reads a 256-level table'),
            ('LEVEL255', 'growth-level', 'arm9', 0x02068824, '10b51521141cfff785fe0749fff79cff064a01211068a04203d8491c121d6529f8db481e10bdc046c05a1c02c45a1c02', '70b5141c1521fff785fefff7b5ff061c0125a8003058a04202d80135ff2df8dd013d301caef7e6f8281c70bdc046c046', 'level from experience scans 255 levels'),
        ],
    },
    'PT': {
        "narc": 'poketool/personal/pl_growtbl.narc',
        "sites": [
            ('LEVEL255', 'exp-cap-1', 'arm9', 0x0207560C, '6421', 'ff21', 'experience gain stops at the level-cap experience'),
            ('LEVEL255', 'exp-cap-2', 'arm9', 0x0207561C, '6421', 'ff21', 'experience gain stops at the level-cap experience'),
            ('LEVEL255', 'levelup-max', 'arm9', 0x02076B4A, '6421', 'ff21', 'level-up check: experience cap'),
            ('LEVEL255', 'levelup-next', 'arm9', 0x02076B68, '642902d9', '002902d1', 'level-up check: next level'),
            ('LEVEL255', 'candy-check', 'arm9', 0x02096346, '6428', 'ff28', 'Rare Candy usable below the cap'),
            ('LEVEL255', 'candy-apply', 'arm9', 0x02096892, '6428', 'ff28', 'Rare Candy applies below the cap'),
            ('LEVEL255', 'summary-info', 'arm9', 0x0209053C, '6428', 'ff28', 'summary: experience to next level'),
            ('LEVEL255', 'summary-data', 'arm9', 0x0208D17A, '6429', 'ff29', 'summary: next-level experience'),
            ('LEVEL255', 'summary-bar', 'arm9', 0x0208D86A, '6428', 'ff28', 'summary: experience bar'),
            ('LEVEL255', 'battle-exp', 'ov16', 0x02248DE8, '6428', 'ff28', 'battle: experience given below the cap'),
            ('LEVEL255', 'healthbox-bar', 'ov16', 0x02267E42, '6428', 'ff28', 'battle: experience bar'),
            ('LEVEL255', 'bparty-init', 'ov13', 0x02220EFE, '6429', 'ff29', 'battle party screen: next-level experience'),
            ('LEVEL255', 'bparty-bar', 'ov13', 0x022212DA, '6429', 'ff29', 'battle party screen: experience bar'),
            ('LEVEL255', 'bparty-text', 'ov13', 0x02222172, '6428', 'ff28', 'battle party screen: experience to next level'),
            ('LEVEL255', 'daycare', 'ov5', 0x021E6270, '6428', 'ff28', 'Day Care: experience below the cap'),
            ('LEVEL255', 'poketch-daycare', 'ov40', 0x02256740, '642f00d96427', 'ff2f00d9ff27', 'Poketch Day-Care Checker level display'),
            ('EVTOTAL', 'vitamin-check', 'arm9', 0x02096710, 'fe010000', 'fa050000', 'vitamins: total check'),
            ('EVTOTAL', 'vitamin-apply', 'arm9', 0x02096F18, 'fe010000', 'fa050000', 'vitamins: total clamp'),
            ('EVTOTAL', 'battle-evs', 'ov16', 0x0224995C, 'fe010000', 'fa050000', 'battle EV gain: total'),
            ('LEVEL255', 'growth-exp', 'arm9', 0x02075B00, '70b5061c0d1c082e01dbacf733ff652d01ddacf72fff652100208900a2f712fb041c301c211cfff7ddffa8002558201ca2f748fb281c70bd', '30b50d1c00f006f8a9004558a2f75afb281c30bd30b5051c00208121c900a2f711fb041c011c281cfff7dcff201c30bdc046c046c046c046', 'experience lookup reads a 256-level table'),
            ('LEVEL255', 'growth-level', 'arm9', 0x02075B9C, '10b51521141cfff785fe0749fff79cff064a01211068a04203d8491c121d6529f8db481e10bdc0467c061c0280061c02', '70b5141c1521fff785fefff7b5ff061c0125a8003058a04202d80135ff2df8dd013d301ca2f700fb281c70bdc046c046', 'level from experience scans 255 levels'),
        ],
    },
    'PT0': {
        "narc": 'poketool/personal/pl_growtbl.narc',
        "sites": [
            ('LEVEL255', 'exp-cap-1', 'arm9', 0x02075518, '6421', 'ff21', 'experience gain stops at the level-cap experience'),
            ('LEVEL255', 'exp-cap-2', 'arm9', 0x02075528, '6421', 'ff21', 'experience gain stops at the level-cap experience'),
            ('LEVEL255', 'levelup-max', 'arm9', 0x02076A56, '6421', 'ff21', 'level-up check: experience cap'),
            ('LEVEL255', 'levelup-next', 'arm9', 0x02076A74, '642902d9', '002902d1', 'level-up check: next level'),
            ('LEVEL255', 'candy-check', 'arm9', 0x020961A2, '6428', 'ff28', 'Rare Candy usable below the cap'),
            ('LEVEL255', 'candy-apply', 'arm9', 0x020966EE, '6428', 'ff28', 'Rare Candy applies below the cap'),
            ('LEVEL255', 'summary-info', 'arm9', 0x02090398, '6428', 'ff28', 'summary: experience to next level'),
            ('LEVEL255', 'summary-data', 'arm9', 0x0208CFD6, '6429', 'ff29', 'summary: next-level experience'),
            ('LEVEL255', 'summary-bar', 'arm9', 0x0208D6C6, '6428', 'ff28', 'summary: experience bar'),
            ('LEVEL255', 'battle-exp', 'ov16', 0x02248C48, '6428', 'ff28', 'battle: experience given below the cap'),
            ('LEVEL255', 'healthbox-bar', 'ov16', 0x02267C72, '6428', 'ff28', 'battle: experience bar'),
            ('LEVEL255', 'bparty-init', 'ov13', 0x02220D5E, '6429', 'ff29', 'battle party screen: next-level experience'),
            ('LEVEL255', 'bparty-bar', 'ov13', 0x0222113A, '6429', 'ff29', 'battle party screen: experience bar'),
            ('LEVEL255', 'bparty-text', 'ov13', 0x02221FD2, '6428', 'ff28', 'battle party screen: experience to next level'),
            ('LEVEL255', 'daycare', 'ov5', 0x021E60D0, '6428', 'ff28', 'Day Care: experience below the cap'),
            ('LEVEL255', 'poketch-daycare', 'ov40', 0x02256420, '642f00d96427', 'ff2f00d9ff27', 'Poketch Day-Care Checker level display'),
            ('EVTOTAL', 'vitamin-check', 'arm9', 0x0209656C, 'fe010000', 'fa050000', 'vitamins: total check'),
            ('EVTOTAL', 'vitamin-apply', 'arm9', 0x02096D74, 'fe010000', 'fa050000', 'vitamins: total clamp'),
            ('EVTOTAL', 'battle-evs', 'ov16', 0x022497BC, 'fe010000', 'fa050000', 'battle EV gain: total'),
            ('LEVEL255', 'growth-exp', 'arm9', 0x02075A0C, '70b5061c0d1c082e01dbacf7adff652d01ddacf7a9ff652100208900a2f78cfb041c301c211cfff7ddffa8002558201ca2f7c2fb281c70bd', '30b50d1c00f006f8a9004558a2f7d4fb281c30bd30b5051c00208121c900a2f78bfb041c011c281cfff7dcff201c30bdc046c046c046c046', 'experience lookup reads a 256-level table'),
            ('LEVEL255', 'growth-level', 'arm9', 0x02075AA8, '10b51521141cfff785fe0749fff79cff064a01211068a04203d8491c121d6529f8db481e10bdc046dc041c02e0041c02', '70b5141c1521fff785fefff7b5ff061c0125a8003058a04202d80135ff2df8dd013d301ca2f77afb281c70bdc046c046', 'level from experience scans 255 levels'),
        ],
    },
    'HGSS': {
        "narc": 'a/0/0/3',
        "sites": [
            ('LEVEL255', 'exp-cap-1', 'arm9', 0x0206F806, '6421', 'ff21', 'experience gain stops at the level-cap experience'),
            ('LEVEL255', 'exp-cap-2', 'arm9', 0x0206F816, '6421', 'ff21', 'experience gain stops at the level-cap experience'),
            ('LEVEL255', 'levelup-max', 'arm9', 0x02070DEA, '6421', 'ff21', 'level-up check: experience cap'),
            ('LEVEL255', 'levelup-next', 'arm9', 0x02070E08, '642902d9', '002902d1', 'level-up check: next level'),
            ('LEVEL255', 'candy-check', 'arm9', 0x0208FEEA, '6428', 'ff28', 'Rare Candy usable below the cap'),
            ('LEVEL255', 'candy-apply', 'arm9', 0x02090438, '6428', 'ff28', 'Rare Candy applies below the cap'),
            ('LEVEL255', 'summary-info', 'arm9', 0x0208CF1C, '6428', 'ff28', 'summary: experience to next level'),
            ('LEVEL255', 'summary-data', 'arm9', 0x020899B8, '6429', 'ff29', 'summary: next-level experience'),
            ('LEVEL255', 'summary-bar', 'arm9', 0x0208A1AE, '6428', 'ff28', 'summary: experience bar'),
            ('LEVEL255', 'battle-exp', 'ov12', 0x02245A2C, '6428', 'ff28', 'battle: experience given below the cap'),
            ('LEVEL255', 'healthbox-bar', 'ov12', 0x02265962, '6428', 'ff28', 'battle: experience bar'),
            ('LEVEL255', 'bparty-init', 'ov8', 0x0221D30A, '6429', 'ff29', 'battle party screen: next-level experience'),
            ('LEVEL255', 'bparty-bar', 'ov8', 0x0221D6E6, '6429', 'ff29', 'battle party screen: experience bar'),
            ('LEVEL255', 'bparty-text', 'ov8', 0x0221E50A, '6428', 'ff28', 'battle party screen: experience to next level'),
            ('LEVEL255', 'daycare', 'arm9', 0x0206C010, '6428', 'ff28', 'Day Care: experience below the cap'),
            ('LEVEL255', 'pokewalker', 'ov112', 0x021EE8CE, '6428', 'ff28', 'Pokewalker return: experience below the cap'),
            ('EVTOTAL', 'vitamin-check', 'arm9', 0x020902B4, 'fe010000', 'fa050000', 'vitamins: total check'),
            ('EVTOTAL', 'vitamin-apply', 'arm9', 0x02090AD8, 'fe010000', 'fa050000', 'vitamins: total clamp'),
            ('EVTOTAL', 'battle-evs', 'ov12', 0x022465A4, 'fe010000', 'fa050000', 'battle EV gain: total'),
            ('LEVEL255', 'growth-exp', 'arm9', 0x0206FD30, '70b5061c0d1c082e01dbb5f7effb652d01ddb5f7ebfb652100208900aaf79efe041c301c211cfff7ddffa8002558201caaf7d4fe281c70bd', '30b50d1c00f006f8a9004558aaf7e6fe281c30bd30b5051c00208121c900aaf79dfe041c011c281cfff7dcff201c30bdc046c046c046c046', 'experience lookup reads a 256-level table'),
            ('LEVEL255', 'growth-level', 'arm9', 0x0206FDCC, '10b51521141cfff769fe0749fff79cff064a01211068a04203d8491c121d6529f8db481e10bdc0461c421d0220421d02', '70b5141c1521fff769fefff7b5ff061c0125a8003058a04202d80135ff2df8dd013d301caaf78cfe281c70bdc046c046', 'level from experience scans 255 levels'),
        ],
    },
}


def site_set(d, g):
    if g != 'PT':
        return g
    m = load(bytearray(d), 'arm9')
    for k in ('PT', 'PT0'):
        blk, sid, reg, addr, old, new, what = SITES[k]['sites'][0]
        cur = bytes(m['data'][addr - m['ram']:addr - m['ram'] + len(old) // 2]).hex()
        if cur in (old, new):
            return k
    return g


CURVES = ['medium_fast', 'erratic', 'fluctuating', 'medium_slow', 'fast', 'slow', 'medium_fast', 'medium_fast']
LEVELS = 256


def curve_exp(curve, n):
    if n <= 1:
        return 0
    if curve == 'medium_fast':
        return n ** 3
    if curve == 'fast':
        return 4 * n ** 3 // 5
    if curve == 'slow':
        return 5 * n ** 3 // 4
    if curve == 'medium_slow':
        return 6 * n ** 3 // 5 - 15 * n * n + 100 * n - 140
    if curve == 'erratic':
        if n <= 50:
            return n ** 3 * (100 - n) // 50
        if n <= 68:
            return n ** 3 * (150 - n) // 100
        if n <= 98:
            return n ** 3 * ((1911 - 10 * n) // 3) // 500
        if n <= 100:
            return n ** 3 * (160 - n) // 100
        return 3 * n ** 3 // 5
    if curve == 'fluctuating':
        if n <= 15:
            return n ** 3 * ((n + 1) // 3 + 24) // 50
        if n <= 36:
            return n ** 3 * (n + 14) // 50
        return n ** 3 * (n // 2 + 32) // 50
    raise ValueError(curve)


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def crc16(data):
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def unblz(packed):
    n = len(packed)
    a, extra = struct.unpack_from("<II", packed, n - 8)
    buf = bytearray(packed) + bytearray(extra)
    top = n - (a & 0xFFFFFF)
    src = n - (a >> 24)
    dst = n + extra
    while src > top:
        src -= 1
        flags = buf[src]
        for _ in range(8):
            if flags & 0x80:
                b1, b2 = buf[src - 1], buf[src - 2]
                src -= 2
                disp = (((b1 << 8) | b2) & 0xFFF) + 2
                for _ in range((b1 >> 4) + 3):
                    dst -= 1
                    buf[dst] = buf[dst + 1 + disp]
            else:
                src -= 1
                dst -= 1
                buf[dst] = buf[src]
            flags = (flags << 1) & 0xFF
            if src <= top:
                break
    if dst != top:
        return None
    return bytes(buf)


def pad_to(comp, size):
    k = size - len(comp)
    if k < 0:
        return None
    if k == 0:
        return comp
    a, extra = struct.unpack_from("<II", comp, len(comp) - 8)
    hl, rl = a >> 24, a & 0xFFFFFF
    if hl + k > 0xFF or extra < k:
        return None
    return comp[:-8] + b"\xff" * k + struct.pack("<II", ((hl + k) << 24) | (rl + k), extra - k)


def file_range(d, fid):
    return struct.unpack_from("<2I", d, u32(d, 0x48) + 8 * fid)


def arm9_compressed(d):
    off, size = u32(d, 0x20), u32(d, 0x2C)
    packed = bytes(d[off:off + size])
    for k in range(0, min(len(packed), 0x8000), 4):
        if packed[k:k + 8] == bytes.fromhex("2106c0dedec00621"):
            return off, packed, u32(packed, k - 0x1C + 0x14) != 0
    raise SystemExit("arm9 module parameters not found")


def load(d, reg):
    if reg == 'arm9':
        off, packed, comp = arm9_compressed(d)
        data = bytearray(cc.decompress(packed)) if comp else bytearray(packed)
        if comp and unblz(packed) != bytes(data):
            raise SystemExit("arm9: decompressors disagree")
        return {"reg": reg, "ram": u32(d, 0x28), "off": off, "packed": packed, "data": data, "comp": comp}
    oid = int(reg[2:])
    ovt, ovn = u32(d, 0x50), u32(d, 0x54) // 32
    e = ovt + 32 * oid
    if oid >= ovn or u32(d, e) != oid:
        raise SystemExit("overlay %d not found" % oid)
    ram, rsz, fid, cw = u32(d, e + 4), u32(d, e + 8), u32(d, e + 0x18), u32(d, e + 0x1C)
    s, en = file_range(d, fid)
    packed = bytes(d[s:en])
    comp = bool(cw & 0x01000000)
    data = bytearray(cc.decompress(packed)) if comp else bytearray(packed)
    if comp and unblz(packed) != bytes(data):
        raise SystemExit("overlay %d: decompressors disagree" % oid)
    if len(data) != rsz:
        raise SystemExit("overlay %d is %X bytes, table says %X" % (oid, len(data), rsz))
    return {"reg": reg, "oid": oid, "ram": ram, "entry": e, "fid": fid, "cw": cw, "off": s, "end": en, "packed": packed, "data": data, "comp": comp}


def check_packed(packed, data, what):
    if cc.decompress(packed) != data or unblz(packed) != data:
        raise SystemExit("%s: recompressed code does not decompress to the edited code; nothing written" % what)


def repack(d, m, starts):
    data = bytes(m["data"])
    if not m["comp"]:
        d[m["off"]:m["off"] + len(data)] = data
        return "%s: written in place" % m["reg"]
    old = m["packed"]
    if m["reg"] == 'arm9':
        comp = cc.compress(data, True)
        new = pad_to(comp, len(old))
        if new is None:
            raise SystemExit("arm9 recompressed to %X bytes, more than the %X it has; nothing written" % (len(comp), len(old)))
        if new[:0x4000] != old[:0x4000]:
            raise SystemExit("arm9: first 0x4000 bytes changed; nothing written")
        check_packed(new, data, 'arm9')
        d[m["off"]:m["off"] + len(new)] = new
        return "arm9: recompressed %X bytes, padded to %X" % (len(comp), len(old))
    s, en = m["off"], m["end"]
    comp = cc.compress(data, False)
    new = pad_to(comp, len(old))
    if new is not None:
        check_packed(new, data, m["reg"])
        d[s:en] = new
        return "%s: recompressed %X bytes, padded to %X" % (m["reg"], len(comp), len(old))
    nxt = min(x for x in starts if x > s)
    if s + len(comp) > nxt or d[en:s + len(comp)] != b"\xff" * max(0, s + len(comp) - en):
        raise SystemExit("%s recompressed to %X bytes and does not fit; nothing written" % (m["reg"], len(comp)))
    check_packed(comp, data, m["reg"])
    d[s:s + len(comp)] = comp
    if s + len(comp) < en:
        d[s + len(comp):en] = b"\xff" * (en - s - len(comp))
    struct.pack_into("<I", d, m["entry"] + 0x1C, (m["cw"] & 0xFF000000) | len(comp))
    struct.pack_into("<I", d, u32(d, 0x48) + 8 * m["fid"] + 4, s + len(comp))
    return "%s: recompressed %X bytes (was %X), FAT end and overlay table size updated" % (m["reg"], len(comp), len(old))


def narc_parse(blob):
    if blob[:4] != b'NARC':
        raise SystemExit("growth table is not a NARC")
    h = struct.unpack_from('<H', blob, 0x0C)[0]
    if blob[h:h + 4] != b'BTAF':
        raise SystemExit("growth table: no BTAF")
    bsz, n = struct.unpack_from('<IH', blob, h + 4)
    ents = [struct.unpack_from('<II', blob, h + 12 + 8 * i) for i in range(n)]
    p = h + bsz
    btnf = bytes(blob[p:p + u32(blob, p + 4)])
    p += len(btnf)
    if blob[p:p + 4] != b'GMIF':
        raise SystemExit("growth table: no GMIF")
    g = p + 8
    return blob[:h], btnf, [bytes(blob[g + s:g + e]) for s, e in ents]


def narc_build(head, btnf, files):
    gm = bytearray()
    offs = []
    for f in files:
        offs.append((len(gm), len(gm) + len(f)))
        gm += f
        while len(gm) % 4:
            gm.append(0xFF)
    btaf = bytearray(b'BTAF' + struct.pack('<IHH', 12 + 8 * len(files), len(files), 0))
    for s, e in offs:
        btaf += struct.pack('<II', s, e)
    body = bytes(btaf) + btnf + b'GMIF' + struct.pack('<I', 8 + len(gm)) + bytes(gm)
    head = bytearray(head)
    struct.pack_into('<I', head, 8, len(head) + len(body))
    return bytes(head) + body


def growth_tables(old_files):
    if len(old_files) != 8:
        raise SystemExit("growth table has %d members, expected 8" % len(old_files))
    new = []
    for k, f in enumerate(old_files):
        if len(f) == LEVELS * 4:
            raise SystemExit("growth table already holds %d levels" % LEVELS)
        if len(f) != 404:
            raise SystemExit("growth table member %d is %d bytes, expected 404" % (k, len(f)))
        vals = list(struct.unpack('<101I', f))
        for n in range(2, 101):
            if vals[n] != curve_exp(CURVES[k], n):
                raise SystemExit("growth table member %d level %d is not the retail value" % (k, n))
        vals += [curve_exp(CURVES[k], n) for n in range(101, LEVELS)]
        new.append(struct.pack('<%dI' % LEVELS, *vals))
    return new


def fnt_id(d, path):
    fnt, fntsz = u32(d, 0x40), u32(d, 0x44)
    fid = ndspy.fnt.load(bytes(d[fnt:fnt + fntsz])).idOf(path)
    if fid is None:
        raise SystemExit("%s not found" % path)
    return fid


def replace_file(d, fid, blob):
    fat, fatsz = u32(d, 0x48), u32(d, 0x4C)
    count = fatsz // 8
    s, e = file_range(d, fid)
    nxt = min([file_range(d, i)[0] for i in range(count) if i != fid and file_range(d, i)[0] >= e] + [len(d)])
    if s + len(blob) <= nxt:
        d[s:s + len(blob)] = blob
        if s + len(blob) < e:
            d[s + len(blob):e] = b'\xff' * (e - s - len(blob))
        struct.pack_into('<II', d, fat + 8 * fid, s, s + len(blob))
        return s
    used = max(file_range(d, i)[1] for i in range(count))
    start = (used + 0x1FF) & ~0x1FF
    end = start + len(blob)
    if end > len(d):
        raise SystemExit("no room at the end of the ROM for the growth table")
    tail = bytes(d[start:end])
    if tail.strip(b'\xff') and tail.strip(b'\x00'):
        raise SystemExit("the ROM tail at %X is not padding" % start)
    d[s:e] = b'\xff' * (e - s)
    d[start:end] = blob
    struct.pack_into('<II', d, fat + 8 * fid, start, end)
    if end > u32(d, 0x80):
        struct.pack_into('<I', d, 0x80, end)
        struct.pack_into('<H', d, 0x15E, crc16(bytes(d[0:0x15E])))
    return start


def signature_rows(d, g, name, rev, blocks):
    rows = []
    regs = {}
    g = site_set(d, g)
    for blk, sid, reg, addr, old, new, what in SITES[g]["sites"]:
        if blk not in blocks:
            continue
        if reg not in regs:
            regs[reg] = load(d, reg)
        m = regs[reg]
        where = "%s RAM 0x%08X (%s)" % (reg, addr, sid)
        if m["comp"]:
            where += "; %s is compressed in the ROM file, read it in running memory" % reg
            off = None
        else:
            off = m["off"] + addr - m["ram"]
            where += "; ROM file offset is the offset field"
        rows.append({"game": name, "revision": rev, "block": blk, "where": where, "offset": off if off is not None else "ram:0x%08X" % addr,
                     "ram": "0x%08X" % addr, "retail_hex": old, "patched_hex": new})
    if "LEVEL255" in blocks:
        path = SITES[g]["narc"]
        rows.append({"game": name, "revision": rev, "block": "LEVEL255", "where": "romfs %s, offset in the file: BTAF entry of member 0 (start, end)" % path,
                     "offset": 0x1C, "retail_hex": "0000000094010000", "patched_hex": "0000000000040000"})
    return rows


def main():
    ap = argparse.ArgumentParser(description="Un-Nerf level-255 and EV-total blocks for Pokemon Diamond, Pearl, Platinum, HeartGold and SoulSilver (USA)")
    ap.add_argument("rom")
    ap.add_argument("--out")
    ap.add_argument("--blocks", help="comma list; default is the BLOCKS list at the top of this file")
    ap.add_argument("--check", action="store_true", help="only check that every site holds its retail bytes")
    ap.add_argument("--signatures", help="write the signature rows of the chosen blocks to this JSON file")
    a = ap.parse_args()
    blocks = [b.strip() for b in a.blocks.split(",") if b.strip()] if a.blocks is not None else list(BLOCKS)
    for b in blocks:
        if b not in ("LEVEL255", "EVTOTAL"):
            raise SystemExit("unknown block %r" % b)
    src = bytes(open(a.rom, "rb").read())
    d = bytearray(src)
    code = bytes(d[0x0C:0x10]).decode("ascii", "replace")
    if code not in GAMES:
        raise SystemExit("game code %r is not Diamond, Pearl, Platinum, HeartGold or SoulSilver (USA)" % code)
    g, name, rev = GAMES[code]
    if d[0x1E] != rev:
        raise SystemExit("ROM revision byte is %d; these blocks are for revision %d" % (d[0x1E], rev))
    if a.signatures:
        json.dump(signature_rows(d, g, name, "rev %d" % rev, blocks), open(a.signatures, "w"), indent=1)
    regs = {}
    plan = []
    for blk, sid, reg, addr, old, new, what in SITES[g]["sites"]:
        if blk not in blocks:
            continue
        if reg not in regs:
            regs[reg] = load(d, reg)
        m = regs[reg]
        o = addr - m["ram"]
        cur = bytes(m["data"][o:o + len(old) // 2])
        if cur.hex() == new:
            raise SystemExit("block %s site %s at %08X is already patched; nothing written" % (blk, sid, addr))
        if cur.hex() != old:
            raise SystemExit("block %s site %s at %08X does not hold the expected bytes; nothing written" % (blk, sid, addr))
        plan.append((blk, sid, reg, o, bytes.fromhex(new)))
    narc = None
    if "LEVEL255" in blocks:
        fid = fnt_id(d, SITES[g]["narc"])
        s, e = file_range(d, fid)
        head, btnf, files = narc_parse(bytes(d[s:e]))
        narc = (fid, narc_build(head, btnf, growth_tables(files)))
    print("%s: %d code sites%s checked for %s" % (name, len(plan), " and the growth table" if narc else "", ",".join(blocks) or "no block"))
    if a.check or not plan:
        return 0
    if not a.out:
        raise SystemExit("give --out")
    if os.path.abspath(a.out) == os.path.abspath(a.rom):
        raise SystemExit("refusing to overwrite the input")
    for blk, sid, reg, o, nb in plan:
        regs[reg]["data"][o:o + len(nb)] = nb
    fat, fatsz = u32(src, 0x48), u32(src, 0x4C)
    starts = sorted(s for s, e in (struct.unpack_from("<2I", src, fat + 8 * i) for i in range(fatsz // 8)) if e > s)
    touched = sorted(set(p[2] for p in plan), key=lambda r: (r != 'arm9', int(r[2:]) if r != 'arm9' else 0))
    for reg in touched:
        print(repack(d, regs[reg], starts))
    if narc:
        at = replace_file(d, narc[0], narc[1])
        print("growth table %s: %d bytes at %X" % (SITES[g]["narc"], len(narc[1]), at))
    if d[0x15E:0x160] != struct.pack('<H', crc16(bytes(d[0:0x15E]))):
        raise SystemExit("header CRC is wrong; nothing written")
    open(a.out, "wb").write(d)
    print("output %s" % a.out)
    print("sha1   %s" % sha1(d))
    return 0


if __name__ == "__main__":
    sys.exit(main())
