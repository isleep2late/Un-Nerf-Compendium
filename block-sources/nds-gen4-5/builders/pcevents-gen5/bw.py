#!/usr/bin/env python3
"""PC event delivery (PCEVENTS) for Pokemon Black / White (USA, Europe), over a built LEVEL255 + LIVE ROM.

    python3 bw.py <in.nds> <out.nds> <report.json> [--pgf pgf.pkl] [--tsv events-black-white.tsv] [--work DIR]

Black 2 / White 2 (build.sh, patch.py) append the hook to overlay 33. In Black / White the Mystery Gift card scan
(FindMysteryCard) is in the field overlay 21, and overlays 24-28, 107 and 193 load right after its bss, so the hook
goes to the ITCM autoload block instead (after the LEVEL255 / LIVE caves, arena start moved past it), the same hook.c
compiled with the Black / White addresses (src/bus.defs, src/wus.defs; the SDK file calls are ARM code there).
The card table is the file is2l/pcevents.bin, as in Black 2 / White 2.
"""
import argparse, hashlib, json, os, struct, subprocess, sys, tempfile

H = os.path.dirname(os.path.abspath(__file__))
PG = os.path.join(H, '..', 'postgame')
sys.path.insert(0, os.path.join(PG, 'w3-live45', 'gen5'))
import live_gen5 as LV
from gen5_postgame import Rom
C6 = LV.C6

GAMES = {'IRBO': dict(defs='bus.defs', find=0x021B7834), 'IRAO': dict(defs='wus.defs', find=0x021B784C)}
VERSION = {'IRBO': 21, 'IRAO': 20}
FIND_OV = 21
FIND_STOCK = bytes.fromhex('f8b5061c0f1c151c0024301c211c2a1cfff7ceff002802d03c60281cf8bd641c0c2cf2db0020f8bd')
ITCM = 0x01FF8000
ITCM_LIMIT = 0x7000
REPO = os.path.abspath(os.path.join(H, '..', '..', '..', '..'))
PGF = os.path.join(REPO, 'PKHaX', 'PKHeX.Core', 'Resources', 'legality', 'mgdb', 'pgf.pkl')
TSV = '/home/gyarados/AI/is2l-cloud/results-logs/v105/events/events-black-white.tsv'


def u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def compile_hook(defs, at, work):
    o, e, b = (os.path.join(work, 'hook' + x) for x in ('.o', '.elf', '.bin'))
    subprocess.run(['arm-none-eabi-gcc', '-mthumb', '-mcpu=arm946e-s', '-Os', '-ffreestanding', '-fno-builtin',
                    '-ffunction-sections', '-nostdlib'] + open(os.path.join(H, 'src', defs)).read().split() +
                   ['-DDIAG_AT=0u', '-c', os.path.join(H, 'src', 'hook.c'), '-o', o], check=True)
    subprocess.run(['arm-none-eabi-ld', '--defsym=HOOK_AT=0x%X' % at, '-T', os.path.join(H, 'src', 'link.ld'), o,
                    '-o', e], check=True)
    subprocess.run(['arm-none-eabi-objcopy', '-O', 'binary', e, b], check=True)
    return open(b, 'rb').read()


def parse_fnt(d, o):
    ndirs = struct.unpack_from('<H', d, o + 6)[0]
    dirs = []
    for k in range(ndirs):
        sub, first, parent = struct.unpack_from('<IHH', d, o + 8 * k)
        p, ents = o + sub, []
        while d[p]:
            t = d[p]
            p += 1
            name = bytes(d[p:p + (t & 0x7f)])
            p += t & 0x7f
            sid = None
            if t & 0x80:
                sid = struct.unpack_from('<H', d, p)[0]
                p += 2
            ents.append((name, sid))
        dirs.append([first, parent, ents])
    return dirs


def build_fnt(dirs):
    main, subs = bytearray(), bytearray()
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


def build(src, pgf, tsv, work):
    rom = Rom(bytearray(src))
    if rom.code not in GAMES:
        raise SystemExit('not Black / White USA/EU: %s' % rom.code)
    if 'is2l/pcevents.bin' in rom.paths:
        raise SystemExit('PCEVENTS already in this ROM')
    G = GAMES[rom.code]
    c = C6.Caps(rom, LV.BLZ)
    ov = c.ov[FIND_OV]
    o = G['find'] - ov['ram']
    if bytes(ov['data'][o:o + len(FIND_STOCK)]) != FIND_STOCK:
        raise SystemExit('FindMysteryCard bytes differ')
    lst, start, isz = c.itcm()
    cave = ITCM + isz
    if cave % 0x20:
        raise SystemExit('ITCM end not aligned')
    hook = compile_hook(G['defs'], cave, work)
    blob = hook + b'\0' * ((-len(hook)) % 0x20)
    n = len(blob)
    if isz + n > ITCM_LIMIT:
        raise SystemExit('ITCM: %d + %d bytes is over 0x%X' % (isz, n, ITCM_LIMIT))
    a = c.arm9
    hits = [i for i in range(0, len(a) - 3, 4) if u32(a, i) == cave]
    if len(hits) != 1:
        raise SystemExit('ITCM arena start literal found %d times' % len(hits))
    struct.pack_into('<I', a, hits[0], cave + n)
    a[start + isz:start + isz] = blob
    lst += n
    struct.pack_into('<I', a, lst + 4, isz + n)
    struct.pack_into('<I', a, c.mp, u32(a, c.mp) + n)
    struct.pack_into('<I', a, c.mp + 4, u32(a, c.mp + 4) + n)
    c.arm9_dirty = True
    ov['data'][o:o + 8] = bytes.fromhex('004b1847') + struct.pack('<I', cave | 1)
    c.mark(FIND_OV)
    moved = LV.make_room(rom, c, u32(rom.d, 0x20) + u32(rom.d, 0x2C) + n + 0x400)
    LV._orig_wb(c)
    tbl = os.path.join(work, 'pcevents.bin')
    log = subprocess.run([sys.executable, '-I', os.path.join(H, 'table.py'), pgf, tsv, '2', tbl, 'ENG', str(VERSION[rom.code])], check=True,
                         capture_output=True, text=True).stdout
    table = open(tbl, 'rb').read()
    rom = Rom(rom.d)
    d = rom.d
    dirs = parse_fnt(d, rom.fnt_off)
    nfiles = rom.fat_sz // 8
    dirs.append([nfiles, 0xF000, [(b'pcevents.bin', None)]])
    dirs[0][2].append((b'is2l', 0xF000 | (len(dirs) - 1)))
    fnt = build_fnt(dirs)
    tat = LV.place(rom, len(table))
    d[tat:tat + len(table)] = table
    fat = bytes(d[rom.fat_off:rom.fat_off + rom.fat_sz]) + struct.pack('<II', tat, tat + len(table))
    fntat = LV.place(rom, len(fnt))
    d[fntat:fntat + len(fnt)] = fnt
    fatat = LV.place(rom, len(fat))
    d[fatat:fatat + len(fat)] = fat
    struct.pack_into('<IIII', d, 0x40, fntat, len(fnt), fatat, len(fat))
    struct.pack_into('<H', d, 0x15E, C6.crc16(d[0:0x15E]))
    chk = Rom(d)
    fid = chk.paths['is2l/pcevents.bin']
    if fid != nfiles or chk.file('is2l/pcevents.bin') != table:
        raise SystemExit('table file does not read back')
    rep = dict(game=rom.code, hook_at='0x%08X' % cave, hook_size=len(hook), itcm_before='0x%X' % isz,
               itcm_after='0x%X' % (isz + n), arena_literal='0x%08X' % (c.a9_ram + hits[0]),
               trampoline='overlay %d 0x%08X' % (FIND_OV, G['find']), table_at='0x%X' % tat, table_bytes=len(table),
               cards=u32(table, 0), fid=fid, fnt_at='0x%X' % fntat, fat_at='0x%X' % fatat, moved=moved,
               table_log=log.splitlines())
    return bytes(d), rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom')
    ap.add_argument('out')
    ap.add_argument('report')
    ap.add_argument('--pgf', default=PGF)
    ap.add_argument('--tsv', default=TSV)
    ap.add_argument('--work')
    a = ap.parse_args()
    work = a.work or tempfile.mkdtemp()
    os.makedirs(work, exist_ok=True)
    tsv = a.tsv
    other = os.path.join(os.path.dirname(tsv), 'events-black2-white2.tsv')
    if ',' not in tsv and os.path.exists(other) and os.path.abspath(other) != os.path.abspath(tsv):
        tsv += ',' + other
    d, rep = build(open(a.rom, 'rb').read(), a.pgf, tsv, work)
    open(a.out, 'wb').write(d)
    rep['input_sha1'] = hashlib.sha1(open(a.rom, 'rb').read()).hexdigest()
    rep['output_sha1'] = hashlib.sha1(d).hexdigest()
    json.dump(rep, open(a.report, 'w'), indent=1)
    print(rep['game'], 'cards', rep['cards'], 'hook', rep['hook_at'], rep['output_sha1'])


if __name__ == '__main__':
    main()
