import sys, struct
sys.path.insert(0, sys.argv[1])
from nds import Nds, blz_decompress, blz_compress
from games import GAMES

game, src, hookbin, table, out = sys.argv[2:7]
plant = sys.argv[7] if len(sys.argv) > 7 else ''
G = GAMES[game]
CODE, OV, FIND, HOOK = G['code'], G['ov'], G['find'], G['hook']
r = Nds(open(src, 'rb').read())
d = r.d
assert bytes(d[0xc:0x10]) == CODE.encode(), 'game code is not ' + CODE
FIND_STOCK = bytes.fromhex('f8b5061c0f1c151c0024301c211c2a1cfff7ceff002802d03c60281cf8bd641c0c2cf2db0020f8bd')


def crc16(b):
    c = 0xffff
    for x in b:
        c ^= x
        for _ in range(8):
            c = (c >> 1) ^ 0xa001 if c & 1 else c >> 1
    return c


def parse_fnt():
    o = r.fnt_off
    ndirs = struct.unpack_from('<H', d, o + 6)[0]
    dirs = []
    for k in range(ndirs):
        sub, first, parent = struct.unpack_from('<IHH', d, o + 8 * k)
        p, ents = o + sub, []
        while d[p]:
            t = d[p]; p += 1
            name = bytes(d[p:p + (t & 0x7f)]); p += t & 0x7f
            sid = None
            if t & 0x80:
                sid = struct.unpack_from('<H', d, p)[0]; p += 2
            ents.append((name, sid))
        dirs.append([first, parent, ents])
    return dirs


def build_fnt(dirs):
    main = bytearray()
    subs = bytearray()
    base = 8 * len(dirs)
    for k, (first, parent, ents) in enumerate(dirs):
        main += struct.pack('<IHH', base + len(subs), first, len(dirs) if k == 0 else parent)
        for name, sid in ents:
            if sid is None:
                subs += bytes([len(name)]) + name
            else:
                subs += bytes([len(name) | 0x80]) + name + struct.pack('<H', sid)
        subs.append(0)
    return bytes(main + subs)


ovt = r.overlays()
ov = ovt[OV]
fid = ov[6]
dec = bytearray(blz_decompress(r.file(fid)))
assert len(dec) == ov[2] == HOOK - ov[1], hex(len(dec))
o = FIND - ov[1]
assert bytes(dec[o:o + 0x28]) == FIND_STOCK, 'FindMysteryCard bytes differ from the decomp'
hook = open(hookbin, 'rb').read()
limit = min(x[1] for x in ovt if x[1] >= HOOK and x[1] < HOOK + 0x10000)
assert HOOK + len(hook) <= limit, 'hook does not fit before the next overlay'
if plant != 'no-trampoline':
    dec[o:o + 8] = bytes.fromhex('004b1847') + struct.pack('<I', HOOK | 1)
dec += hook
while len(dec) % 4:
    dec.append(0)
comp = blz_compress(bytes(dec))
assert comp is not None and blz_decompress(comp) == bytes(dec)

tbl = open(table, 'rb').read()
if plant == 'empty-table':
    tbl = struct.pack('<I', 0)
dirs = parse_fnt()
nfiles = r.nfiles()
newdir = 0xf000 | len(dirs)
fname = b'pcevents.bin' if plant != 'wrong-name' else b'pcevent.bin'
dirs.append([nfiles, 0xf000, [(fname, None)]])
dirs[0][2].append((b'is2l', newdir))
fnt = build_fnt(dirs)

used = struct.unpack_from('<I', d, 0x80)[0]
regions = [used, r.fnt_off + r.fnt_len, r.fat_off + r.fat_len, r.ovt9_off + r.ovt9_len]
regions += [struct.unpack_from('<I', d, 0x20 + 16 * k)[0] + struct.unpack_from('<I', d, 0x2c + 16 * k)[0] for k in range(2)]
regions += [struct.unpack_from('<I', d, 0x58)[0] + struct.unpack_from('<I', d, 0x5c)[0]]
if struct.unpack_from('<I', d, 0x68)[0]:
    regions.append(struct.unpack_from('<I', d, 0x68)[0] + 0x23c0)
regions += [b for a, b in (r.fat(i) for i in range(nfiles)) if b > a]
used = max(regions)
end = (used + 0x1ff) & ~0x1ff
blob = bytearray()


def put(b, align=0x200):
    global blob
    while (end + len(blob)) % align:
        blob.append(0xff)
    at = end + len(blob)
    blob += b
    return at


fat = bytearray(d[r.fat_off:r.fat_off + r.fat_len])
ovat = put(comp)
struct.pack_into('<II', fat, 8 * fid, ovat, ovat + len(comp))
tat = put(tbl)
fat += struct.pack('<II', tat, tat + len(tbl))
fntat = put(fnt)
fatat = put(bytes(fat))
newused = end + len(blob)
assert newused <= 0x20000 << d[0x14], 'patched ROM exceeds the cartridge capacity'
if newused > len(d):
    d += b'\xff' * (newused - len(d))
d[end:newused] = blob
ovt_off = r.ovt9_off + 32 * OV
struct.pack_into('<I', d, ovt_off + 8, len(dec))
flags = ov[7] >> 24
struct.pack_into('<I', d, ovt_off + 28, len(comp) | (flags << 24))
struct.pack_into('<IIII', d, 0x40, fntat, len(fnt), fatat, len(fat))
struct.pack_into('<I', d, 0x80, newused)
struct.pack_into('<H', d, 0x15e, crc16(d[:0x15e]))
open(out, 'wb').write(d)
print('ov033', len(r.file(fid)), '->', len(comp), 'ram', hex(ov[2]), '->', hex(len(dec)), 'hook', len(hook))
print('table', len(tbl), 'at', hex(tat), 'fid', nfiles, 'fnt', hex(fntat), 'fat', hex(fatat), 'used', hex(used), '->', hex(newused))
