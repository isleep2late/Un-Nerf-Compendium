import os, sys, json, struct, hashlib, shutil, argparse, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--work', default=os.path.dirname(HERE))
ap.add_argument('--out', required=True)
A = ap.parse_args()
if os.path.exists(A.out):
    raise SystemExit('refusing an existing out folder')
sys.path.insert(0, os.path.join(A.work, 'w5-live-l2', 'tools'))
import live_cfg as C
import build_core as BC
import ips as IPS

EV_SITE = 0x197FC4
WORK = 'WK_EV_SUB_070'
W5REC = os.path.join(A.work, 'w5-live-l2', 'out-20261203-l2b', 'recipe-REMATCH_LIVE-FACILITYHACKMONS_LIVE')
C.REF['lgp']['hooks'] = list(C.REF['lgp']['hooks']) + [('EVENT', EV_SITE)]


def fnv1a64(s):
    h = 0xCBF29CE484222645
    for c in s.encode():
        h ^= c
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def w32(img, a):
    return struct.unpack_from('<I', img, a)[0]


def native_fn(im, name):
    mod0 = struct.unpack_from('<I', im, 4)[0]
    dyn = mod0 + struct.unpack_from('<i', im, mod0 + 4)[0]
    D = {}
    p = dyn
    while True:
        t, v = struct.unpack_from('<qQ', im, p)
        p += 16
        if t == 0:
            break
        D[t] = v
    rel = {}
    for q in range(D[7], D[7] + D[8], 24):
        off, info, add = struct.unpack_from('<QQq', im, q)
        if info & 0xFFFFFFFF == 0x403:
            rel[off] = add
    hits = set()
    s = b'\0' + name.encode() + b'\0'
    i = im.find(s)
    while i >= 0:
        for off, add in rel.items():
            if add == i + 1 and off + 8 in rel:
                hits.add(rel[off + 8])
        i = im.find(s, i + 1)
    assert len(hits) == 1, (name, hits)
    return hits.pop()


def adrp_ldr(img, a):
    w = w32(img, a)
    assert w & 0x9F000000 == 0x90000000, hex(w)
    imm = ((w >> 29) & 3) | (((w >> 5) & 0x7FFFF) << 2)
    if imm & 0x100000:
        imm -= 0x200000
    page = (a & ~0xFFF) + (imm << 12)
    l = w32(img, a + 4)
    assert l & 0xFFC00000 == 0xF9400000 and (l >> 5) & 31 == w & 31, hex(l)
    return page + ((l >> 10) & 0xFFF) * 8


def ldr_imm(img, a, rd, rn):
    l = w32(img, a)
    assert l & 0xFFC00000 == 0xF9400000 and l & 31 == rd and (l >> 5) & 31 == rn, (hex(a), hex(l))
    return ((l >> 10) & 0xFFF) * 8


def facts(game):
    img, te, _ = C.load(game)
    f = {}
    rec = native_fn(img, 'PokePartyRecoverAll')
    f['SITE'] = rec + 0x54
    f['GOT'] = adrp_ldr(img, rec + 0x10)
    assert w32(img, rec + 0x18) == 0xF9400108
    f['GD'] = ldr_imm(img, rec + 0x1C, 19, 8)
    wg = native_fn(img, 'WorkGet')
    assert adrp_ldr(img, wg + 0x10) == f['GOT']
    assert ldr_imm(img, wg + 0x1C, 21, 8) == f['GD']
    f['CONT'] = ldr_imm(img, wg + 0x38, 8, 21)
    f['WORKOBJ'] = ldr_imm(img, wg + 0x3C, 20, 8)
    f['GETWORK'] = C.bl_target(img, wg + 0x6C)
    assert w32(img, wg + 0x64) == 0xF9400661
    ws = native_fn(img, 'WorkSet')
    assert ldr_imm(img, ws + 0x38, 8, 21) == f['CONT'] and ldr_imm(img, ws + 0x3C, 20, 8) == f['WORKOBJ']
    f['SETWORK'] = C.bl_target(img, ws + 0x70)
    if game == 'lgp':
        rimg, rte = img, te
        mv = lambda a: a
    else:
        rimg, rte, _ = C.load('lgp')
        def mv(a):
            n = C.RELOC.find(rimg, rte, img, te, a)
            assert isinstance(n, int), (game, hex(a), n)
            return n
    so = mv(0x198C7C)
    assert ldr_imm(img, so, 8, 20) == f['CONT']
    f['STOROBJ'] = ldr_imm(img, so + 4, 21, 8)
    zo = mv(0x8DBED0)
    assert ldr_imm(img, zo, 8, 20) == f['CONT']
    f['ZUKANOBJ'] = ldr_imm(img, zo + 4, 21, 8)
    zg = mv(0x1D1B40)
    assert w32(img, zg) == 0x91015000 and w32(img, zg + 4) == 0x52841D02, (game, 'zukan load')
    f['ZUKAN_DATA'] = 0x54
    f['ZUKAN_SIZE'] = 0x20E8
    f['SER'] = mv(0x7294C0)
    f['DESER'] = mv(0x7294D0)
    for k in ('SER', 'DESER'):
        assert w32(img, f[k]) == 0xF9404C00, (game, k)
    loop = mv(0x1C1740)
    assert C.bl_target(img, loop + 0x28) == f['DESER']
    add = mv(0x1C0EB0)
    want = rimg[0x1C0EB0:0x1C0EF0]
    got = img[add:add + 0x40]
    for o in range(0, 0x40, 4):
        x, y = w32(want, o), w32(got, o)
        if (x >> 26) in (5, 0x25):
            continue
        assert x == y, (game, 'AddToStorage', hex(o))
    f['HDR'] = 0x3F7F8
    f['SLOTS'] = 0x3F800
    a = add + 0x10
    m1, m2 = w32(img, a), w32(img, a + 4)
    assert (m1 >> 5) & 0xFFFF == 0xF7F8 and (m2 >> 5) & 0xFFFF == 3, (hex(m1), hex(m2))
    assert w32(img, add + 0x38) == w32(rimg, 0x1C0EE8)
    f['WORKHASH'] = fnv1a64(WORK)
    return f


EV = {}
_cfg = BC.cfg_header


def cfg_header(game, f, out):
    r = _cfg(game, f, out)
    e = EV[game]
    t = open(out).read().replace('#define HOOKS "', '#define HOOKS_BASE "')
    t += f'#define HOOKS "{os.path.join(HERE, "src", "hooks_lgpe_ev.h")}"\n'
    t += f'#define EV_TABLE_PATH "{os.path.join(HERE, "data", "events_" + game + ".bin")}"\n'
    for k in ('GOT', 'GD', 'CONT', 'WORKOBJ', 'STOROBJ', 'ZUKANOBJ', 'ZUKAN_DATA', 'ZUKAN_SIZE', 'GETWORK', 'SETWORK', 'SER', 'DESER', 'HDR', 'SLOTS'):
        t += f'#define EV_{k} 0x{e[k]:x}\n'
    t += f'#define EV_WORKHASH 0x{e["WORKHASH"]:x}ULL\n'
    open(out, 'w').write(t)
    return r


BC.cfg_header = cfg_header


def pchtxt(bid, rows, title):
    L = [f'# {title}', f'@nsobid-{bid}', '@flag offset_shift 0x100', '', '@enabled']
    for a, d in rows:
        L.append(f'{a:08X} {d.hex().upper()}')
    L.append('@stop')
    return ('\n'.join(L) + '\n').encode()


def ipsb(rows):
    t = tempfile.mktemp()
    IPS.write(t, rows)
    b = open(t, 'rb').read()
    os.unlink(t)
    return b


def main():
    os.makedirs(A.out)
    rep = {}
    core = os.path.join(A.out, 'core')
    for game in ('lgp', 'lge'):
        EV[game] = facts(game)
        f = BC.build(game, core)
        ev = [h for h in f['hooks'] if h['name'] == 'EVENT']
        assert len(ev) == 1 and ev[0]['site'] == EV[game]['SITE'], (ev, hex(EV[game]['SITE']))
        rows = json.load(open(os.path.join(core, game, 'rows.json')))
        R = lambda L: [(r['addr'], bytes.fromhex(r['data'])) for r in L]
        evrows = [r for L in rows['hooks'].values() for r in L if '(EVENT)' in r['what']]
        rmrows = [r for L in rows['hooks'].values() for r in L if '(EVENT)' not in r['what']]
        assert len(evrows) == 1 and len(rmrows) == 1
        g = C.GAMES[game]
        tid = g['tid']
        src = os.path.join(W5REC, game)
        dst = os.path.join(A.out, 'live', game)
        shutil.copytree(src, dst)
        bid = [x for x in os.listdir(os.path.join(dst, 'atmosphere', 'exefs_patches', 'is2l-unc-livegen'))][0][:-4]
        sub = open(os.path.join(core, game, 'subsdk9'), 'rb').read()
        files = {
            f'atmosphere/contents/{tid}/exefs/subsdk9': sub,
            f'emulator/{tid}/is2l-unc-livegen/exefs/subsdk9': sub,
            f'atmosphere/exefs_patches/is2l-unc-livegen/{bid}.ips': ipsb(R(rows['core'])),
            f'emulator/{tid}/is2l-unc-livegen/exefs/{bid}.pchtxt': pchtxt(bid, R(rows['core']), 'is2l UNC LIVE core'),
            f'atmosphere/exefs_patches/is2l-unc-live-rematch/{bid}.ips': ipsb(R(rmrows)),
            f'emulator/{tid}/is2l-unc-live-rematch/exefs/{bid}.pchtxt': pchtxt(bid, R(rmrows), 'is2l UNC LIVE REMATCH hooks'),
            f'atmosphere/exefs_patches/is2l-unc-pcevents/{bid}.ips': ipsb(R(evrows)),
            f'emulator/{tid}/is2l-unc-pcevents/exefs/{bid}.pchtxt': pchtxt(bid, R(evrows), 'is2l UNC PCEVENTS hook'),
        }
        old_rm = open(os.path.join(src, 'atmosphere', 'exefs_patches', 'is2l-unc-live-rematch', bid + '.ips'), 'rb').read()
        assert files[f'atmosphere/exefs_patches/is2l-unc-live-rematch/{bid}.ips'] == old_rm, 'REMATCH hook row moved'
        for r, b in files.items():
            p = os.path.join(dst, r)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'wb').write(b)
        lines = []
        for dp, _, fs in os.walk(dst):
            for fn in fs:
                if fn == 'SHA1SUMS':
                    continue
                p = os.path.join(dp, fn)
                lines.append(f'{hashlib.sha1(open(p, "rb").read()).hexdigest()}  {os.path.relpath(p, dst)}')
        open(os.path.join(dst, 'SHA1SUMS'), 'w').write('\n'.join(sorted(lines, key=lambda x: x[42:])) + '\n')
        rep[game] = {'tid': tid, 'build_id': bid, 'subsdk9_sha1': hashlib.sha1(sub).hexdigest(), 'blob': f['blob']['size'],
                     'facts': {k: (hex(v) if isinstance(v, int) else v) for k, v in EV[game].items()},
                     'event_row': evrows[0], 'core_rows': rows['core'],
                     'events': struct.unpack_from('<I', open(os.path.join(HERE, 'data', f'events_{game}.bin'), 'rb').read(), 8)[0]}
    json.dump(rep, open(os.path.join(A.out, 'report.json'), 'w'), indent=1)
    print(json.dumps({g: {k: v for k, v in r.items() if k not in ('core_rows',)} for g, r in rep.items()}, indent=1))


main()
