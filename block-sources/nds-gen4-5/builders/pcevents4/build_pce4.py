import argparse, hashlib, os, struct, subprocess, sys, tempfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, 'tools'), HERE]
from ndsfs import *
from games import GAMES
import pk4

ITCM = 0x01FF8000
MAGIC = 0x34454350
PCD = 856
PGT = 260
SYNTH_BASE = 2000


def sha1(b):
    return hashlib.sha1(b).hexdigest()


LANG_IDS = {'JPN': 1, 'ENG': 2, 'FRE': 3, 'ITA': 4, 'GER': 5, 'SPA': 7, 'KOR': 8}


def card_lang(rec):
    if u16(rec, 0) not in (1, 2):
        return 0
    p = rec[8:8 + 236]
    if not pk4.is_plain(p):
        p = pk4.decrypt(p)
    return p[0x17]


def load_rows(tsv, pkl, synth_base=SYNTH_BASE, lang=None, all_rows=False):
    db = open(pkl, 'rb').read()
    lines = open(tsv, encoding='utf-8').read().splitlines()
    cols = lines[0].split('\t')
    ref = cols.index('pkhex_ref')
    lcol = cols.index('languages')
    rows, seen, synth, dup, used = [], set(), synth_base, [], set()
    for ln in lines[1:]:
        f = ln.split('\t')
        if len(f) <= ref or not f[ref].startswith('wc4.pkl#'):
            continue
        if lang and lang not in f[lcol].split(','):
            continue
        parts = [int(part.split('#')[1]) for part in f[ref].split(';')]
        if all_rows:
            parts.sort(key=lambda k: 0 if card_lang(db[k * PCD:(k + 1) * PCD]) == LANG_IDS.get(lang, 2) else 1)
        for k in parts:
            rec = db[k * PCD:(k + 1) * PCD]
            typ = u16(rec, 0)
            if not 0 < typ < 14:
                continue
            cid = u16(rec, 0x150)
            if cid == 0 or cid > 2046:
                cid = synth
                synth += 1
            if cid in seen:
                if not all_rows or k in used or synth > 2046:
                    dup.append((k, cid))
                    continue
                cid = synth
                synth += 1
            seen.add(cid)
            used.add(k)
            pgt = bytearray(rec[:PGT])
            if typ in (1, 2) and pk4.is_plain(pgt[8:8 + 236]):
                pgt[8:8 + 236] = pk4.encrypt(pgt[8:8 + 236])
            rows.append((cid, typ, bytes(pgt), k, f[1]))
            break
    return rows, dup


def table_blob(rows, magic=MAGIC, ids_only=False):
    b = bytearray(struct.pack('<4I', magic, len(rows), 0, 0))
    for cid, typ, pgt, _, _ in rows:
        b += struct.pack('<HH', cid, typ) + (b'' if ids_only else pgt)
    return bytes(b)


NREAD_BY_ID = bytes.fromhex('18b581b0049c00948c00')


def narc_host(d, a, ram, path):
    sys.path.insert(0, os.path.join(HERE, '..', 'postgame', 'dp'))
    import romfs
    hits = [o for o in range(0, len(a) - 0x18, 2) if a[o:o + 10] == NREAD_BY_ID and a[o + 10] == 3 and a[o + 11] == 0x49]
    if len(hits) != 1:
        raise SystemExit('ReadFromNarcMemberByIdPair found %d times' % len(hits))
    o = hits[0]
    lst = u32(a, ((o + 10 + 4) & ~3) + 3 * 4)
    names = []
    for k in range(0, 1000):
        q = u32(a, lst - ram + 4 * k)
        if not ram <= q < ram + len(a):
            break
        e = a.index(b'\0', q - ram)
        names.append(bytes(a[q - ram:e]).decode('ascii', 'replace'))
    if names.count(path) != 1:
        raise SystemExit('%s is %d times in the NARC list' % (path, names.count(path)))
    fid = romfs.fnt_lookup(d, path)
    s, e = romfs.fat_entry(d, fid)
    files, btnf, head = romfs.narc_unpack(bytes(d[s:e]))
    return dict(nread=ram + o, narc_id=names.index(path), fid=fid, files=files, btnf=btnf, head=head, romfs=romfs)


def compile_cave(g, cave, table, work, host=None):
    src = os.path.join(HERE, 'src', g.get('src', 'pce4.c'))
    obj = os.path.join(work, 'pce4.o')
    defs = ['-DA_SMG=0x%X' % g['smg'], '-DA_RANDOM=0x%X' % g['random'], '-DA_FREEINT=0x%X' % g['freeint']]
    if host:
        defs += ['-DA_NREAD=0x%X' % host['nread'], '-DNARC_ID=%d' % host['narc_id'], '-DNARC_FILE=%d' % len(host['files'])]
    if 'checksum' in g:
        defs += ['-DA_CHECKSUM=0x%X' % g['checksum'], '-DSAVE_ENTRY=%d' % g['save_entry'], '-DTYPE_MAX=%d' % g['type_max']]
    subprocess.run(['arm-none-eabi-gcc', '-mcpu=arm946e-s', '-mthumb', '-Os', '-ffreestanding', '-fno-builtin',
                    '-nostdlib', '-fno-common'] + defs + ['-c', src, '-o', obj], check=True)
    size = None
    for _ in range(2):
        tab_at = cave + (size or 0x400)
        elf = os.path.join(work, 'pce4.elf')
        subprocess.run(['arm-none-eabi-ld', '-e', '0', '-Ttext=0x%08X' % cave, '--defsym', 'pce4_tab=0x%08X' % tab_at,
                        '-o', elf, obj], check=True)
        binp = os.path.join(work, 'pce4.bin')
        subprocess.run(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.text', elf, binp], check=True)
        code = open(binp, 'rb').read()
        size = (len(code) + 3) & ~3
    syms = {}
    for line in subprocess.run(['arm-none-eabi-nm', elf], check=True, capture_output=True, text=True).stdout.splitlines():
        p = line.split()
        if len(p) == 3:
            syms[p[2]] = int(p[0], 16)
    if syms['pce4_tab'] != cave + size:
        raise SystemExit('table address mismatch')
    return code + b'\0' * (size - len(code)) + table, syms


def find_cave(a, ram):
    mp = arm9_module_params(a, ram)
    lst = u32(a, mp) - ram
    dest, size, bss = struct.unpack_from('<3I', a, lst)
    if dest != ITCM:
        raise SystemExit('first autoload block is not ITCM')
    end = dest + size + bss
    hits = [i for i in range(0, len(a) - 3, 4) if end <= u32(a, i) <= end + 0x40 and u32(a, i) % 0x20 == 0]
    if len(hits) != 1:
        raise SystemExit('ITCM arena start literal found %d times' % len(hits))
    return u32(a, hits[0]), hits[0]


SIG_LEN = 0x40
SIG_FUNCS = ('hook_get', 'hook_free', 'freeint', 'random', 'checksum')


def sig_mask(a, o, n=SIG_LEN):
    b = bytearray(a[o:o + n])
    i = 0
    while i + 4 <= n:
        h1, h2 = struct.unpack_from('<HH', b, i)
        if h1 & 0xF800 == 0xF000 and h2 & 0xE800 == 0xE800:
            b[i:i + 4] = bytes(4)
            i += 4
            continue
        i += 2
    for i in range((-o) % 4, n - 3, 4):
        if 0x01FF8000 <= u32(b, i) < 0x02400000:
            b[i:i + 4] = bytes(4)
    return bytes(b)


def resolve(a, ram, g):
    bad = [k for k in SIG_FUNCS if k in g['sig'] and sha1(sig_mask(a, g[k] - ram)) != g['sig'][k]]
    if bad:
        raise SystemExit('hooked functions do not match the %s signatures: %s' % (g['name'], ', '.join(bad)))
    smg = {u32(a, g['hook_get'] - ram + o) for o in g['smg_lit']}
    if len(smg) != 1:
        raise SystemExit('sMysteryGift literals disagree: %s' % sorted(hex(x) for x in smg))
    smg = smg.pop()
    if not 0x02000000 <= smg < 0x02400000 or smg not in {u32(a, g['hook_free'] - ram + o) for o in range(0, SIG_LEN, 4)}:
        raise SystemExit('sMysteryGift literal not shared by the free hook')
    if g['freeint'] | 1 != u32(a, g['hook_free'] - ram + 0x10):
        raise SystemExit('free hook no longer calls FreePgtSlotInternal')
    return dict(g, smg=smg)


def thumb_jump(target):
    return bytes.fromhex('004b1847') + struct.pack('<I', target | 1)


def build(rom, g, rows, work, plant=None, table_narc=None):
    d = bytearray(rom)
    h = header(d)
    ram = h['arm9_ram']
    a, mp = arm9_plain(d)
    a = bytearray(a)
    host = None
    if table_narc:
        if g.get('src') != 'pce4dp.c':
            raise SystemExit('--table-narc is only written for Diamond and Pearl')
        host = narc_host(d, a, ram, table_narc)
        narc = host['romfs'].narc_pack(host['files'] + [b''.join(r[2] for r in rows)], host['btnf'], host['head'])
        d = bytearray(host['romfs'].replace_file(bytes(d), host['fid'], narc)[0])
        h = header(d)
    for site in ('hook_get', 'hook_free'):
        o = g[site] - ram
        if o % 4:
            raise SystemExit('hook not word aligned')
    cave, lit = find_cave(a, ram)
    blob, syms = compile_cave(g, cave, table_blob(rows, MAGIC ^ (plant == 'magic'), host is not None), work, host)
    lst = u32(a, mp) - ram
    start = u32(a, mp + 8) - ram
    dest, size, bss = struct.unpack_from('<3I', a, lst)
    pad = cave - (dest + size)
    chunk = b'\0' * pad + blob
    chunk += b'\0' * ((-len(chunk)) % 0x20)
    if dest + size + len(chunk) > ITCM + 0x7000:
        raise SystemExit('ITCM cave too large: %X' % len(chunk))
    n = len(chunk)
    for site, sym in (('hook_get', 'pce4_TryGetFirstValidPgtSlot'), ('hook_free', 'pce4_FreePgtSlot')):
        if plant == 'nofree' and site == 'hook_free':
            continue
        o = g[site] - ram
        a[o:o + 8] = thumb_jump(syms[sym])
    a[start + size:start + size] = chunk
    lst += n
    struct.pack_into('<I', a, lst + 4, size + n)
    struct.pack_into('<I', a, mp, u32(a, mp) + n)
    struct.pack_into('<I', a, mp + 4, u32(a, mp + 4) + n)
    li = lit + (n if lit >= start + size else 0)
    if u32(a, li) != cave:
        raise SystemExit('arena literal moved')
    struct.pack_into('<I', a, li, dest + size + n)
    struct.pack_into('<I', a, mp + 0x14, 0)
    packed = bytearray(blz_compress(bytes(a)))
    struct.pack_into('<I', packed, mp + 0x14, ram + len(packed))
    struct.pack_into('<I', a, mp + 0x14, ram + len(packed))
    if blz_decompress(bytes(packed)) != bytes(a):
        raise SystemExit('arm9 recompression check failed')
    need = h['arm9_off'] + len(packed)
    moved = []
    fat = h['fat']
    spans = [(u32(d, fat + 8 * i), u32(d, fat + 8 * i + 4)) for i in range(h['fat_size'] // 8)]
    lo = min([st for st, en in spans if en > st and st > h['arm9_off']] + [h['ovt9']] * (h['ovt9'] > h['arm9_off']))
    if need > lo:
        cur = (u32(d, 0x80) + 0x1FF) & ~0x1FF
        items = [('ovt', None, h['ovt9'], h['ovt9'] + h['ovt9_size'])] if lo <= h['ovt9'] < need else []
        for i, (st, en) in enumerate(spans):
            if en > st and lo <= st < need:
                items.append(('file', i, st, en))
        fixed = [h['fnt'], h['fat'], u32(d, 0x30), u32(d, 0x68)]
        if any(lo <= x < need for x in fixed):
            raise SystemExit('a fixed ROM item sits where ARM9 must grow')
        for kind, i, st, en in sorted(items, key=lambda t: t[2]):
            blob = bytes(d[st:en])
            if cur + len(blob) > len(d) or set(d[cur:cur + len(blob)]) - {0xFF, 0x00}:
                raise SystemExit('no free room at the ROM end')
            d[cur:cur + len(blob)] = blob
            d[st:en] = b'\xff' * (en - st)
            if kind == 'ovt':
                struct.pack_into('<I', d, 0x50, cur)
            else:
                struct.pack_into('<II', d, fat + 8 * i, cur, cur + len(blob))
            moved.append((kind, i, st, cur))
            cur = (cur + len(blob) + 0x1FF) & ~0x1FF
        struct.pack_into('<I', d, 0x80, max(u32(d, 0x80), cur))
    limit = max(need, h['arm9_off'] + h['arm9_size'])
    d[h['arm9_off']:limit] = b'\xff' * (limit - h['arm9_off'])
    d[h['arm9_off']:h['arm9_off'] + len(packed)] = packed
    struct.pack_into('<I', d, 0x2C, len(packed))
    fix_crc(d)
    return d, dict(cave=cave, cave_bytes=n, code=syms['pce4_tab'] - cave, rows=len(rows), arm9=len(packed),
                   arena_literal=ram + li, moved=moved, get=syms['pce4_TryGetFirstValidPgtSlot'], free=syms['pce4_FreePgtSlot'])


def crc16(data):
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def fix_crc(d):
    struct.pack_into('<H', d, 0x15E, crc16(bytes(d[:0x15E])))


def bps(src, dst):
    def num(v):
        o = bytearray()
        while True:
            x = v & 0x7F
            v >>= 7
            if v == 0:
                o.append(0x80 | x)
                return o
            o.append(x)
            v -= 1
    out = bytearray(b'BPS1') + num(len(src)) + num(len(dst)) + num(0)
    i, n = 0, len(dst)
    while i < n:
        if i < len(src) and src[i] == dst[i]:
            j = i
            while j < n and j < len(src) and src[j] == dst[j]:
                j += 1
            out += num(((j - i - 1) << 2) | 0)
        else:
            j = i
            while j < n and not (j < len(src) and src[j] == dst[j] and j + 8 < n and src[j:j + 8] == dst[j:j + 8]):
                j += 1
            out += num(((j - i - 1) << 2) | 1) + dst[i:j]
        i = j
    out += struct.pack('<I', zlib.crc32(src)) + struct.pack('<I', zlib.crc32(dst))
    out += struct.pack('<I', zlib.crc32(out))
    return bytes(out)


def bps_apply(src, p):
    pos = 4

    def num():
        nonlocal pos
        v, s = 0, 1
        while True:
            x = p[pos]
            pos += 1
            v += (x & 0x7F) * s
            if x & 0x80:
                return v
            s <<= 7
            v += s
    ss, ts, ms = num(), num(), num()
    pos += ms
    out = bytearray()
    while pos < len(p) - 12:
        v = num()
        cmd, ln = v & 3, (v >> 2) + 1
        if cmd == 0:
            out += src[len(out):len(out) + ln]
        elif cmd == 1:
            out += p[pos:pos + ln]
            pos += ln
        else:
            raise SystemExit('unsupported bps action')
    if zlib.crc32(bytes(out)) != struct.unpack_from('<I', p, len(p) - 8)[0]:
        raise SystemExit('bps target crc')
    return bytes(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom')
    ap.add_argument('--out', required=True)
    ap.add_argument('--bps')
    ap.add_argument('--events', default='/home/gyarados/AI/is2l-cloud/results-logs/v105/events')
    ap.add_argument('--pkl', required=True)
    ap.add_argument('--only', type=int, nargs='*')
    ap.add_argument('--plant', choices=['nofree', 'magic'])
    ap.add_argument('--table-out')
    ap.add_argument('--lang')
    ap.add_argument('--table-narc')
    ap.add_argument('--all-rows', action='store_true')
    args = ap.parse_args()
    rom = open(args.rom, 'rb').read()
    code = header(rom)['code']
    if code not in GAMES:
        raise SystemExit('unsupported game code %s' % code)
    a, _ = arm9_plain(rom)
    g = resolve(a, header(rom)['arm9_ram'], GAMES[code])
    if sha1(rom) != g['sha1']:
        print('base is not the clean dump; signatures match, sMysteryGift at 0x%08X' % g['smg'])
    rows, dup = load_rows(os.path.join(args.events, g['tsv']), args.pkl, lang=args.lang, all_rows=args.all_rows)
    if args.only:
        rows = [r for r in rows if r[0] in args.only]
    with tempfile.TemporaryDirectory() as work:
        out, info = build(rom, g, rows, work, args.plant, args.table_narc)
    open(args.out, 'wb').write(out)
    if args.bps:
        p = bps(rom, out)
        if bps_apply(rom, p) != bytes(out):
            raise SystemExit('bps round trip failed')
        open(args.bps, 'wb').write(p)
        info['bps_bytes'] = len(p)
    info['dup_card_ids_dropped'] = dup
    info['base_sha1'] = sha1(rom)
    info['smg'] = g['smg']
    info['out_sha1'] = sha1(out)
    for k, v in info.items():
        print(k, hex(v) if isinstance(v, int) and k not in ('rows', 'cave_bytes', 'arm9', 'bps_bytes') else v)
    if args.table_out:
        with open(args.table_out, 'w') as f:
            for r in rows:
                f.write('%d\t%d\t%d\t%s\n' % (r[0], r[1], struct.unpack_from('<H', pk4.decrypt(r[2][8:244]), 8)[0], r[4]))
    for r in rows:
        print('row', r[0], r[1], 'wc4#%d' % r[3], r[4])


if __name__ == '__main__':
    main()
