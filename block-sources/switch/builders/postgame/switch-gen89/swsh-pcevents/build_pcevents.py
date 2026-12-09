import os, sys, json, struct, hashlib, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
SGC = os.path.dirname(HERE)

ap = argparse.ArgumentParser()
ap.add_argument('--work', default='/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89')
ap.add_argument('--out', required=True)
A = ap.parse_args()
if os.path.exists(A.out):
    raise SystemExit('refusing an existing out folder')
for p in ('w5-live-l2/tools', 'swsh-mod/tools', 'tools/scripts'):
    sys.path.insert(0, os.path.join(A.work, p))
sys.path.insert(0, os.path.join(SGC, 'swsh-unify'))
sys.path.insert(0, HERE)
import live_cfg as C
import build_core as BC
import unify as U
from swshamx import Amx
import p_pcevents as P

C.TEXT_SIZE = 0x10000
C.RO_OFF, C.DATA_OFF = 0x10000, 0x11000
C.MODULE_SIZE = 0x12000
EV_STATE_OFF = 0xE00
EVENT_SITE = 0x14AF728
C.REF['sword']['hooks'] = list(C.REF['sword']['hooks']) + [('EVENT', EVENT_SITE)]
C.SHIELD_PLACE['stubs'] = list(C.SHIELD_PLACE['stubs']) + [0x1900FF4]

SWORD = dict(WORKGET=0x1473310, WORKSET=0x14733C0, PARTY_ADD=0x7840F0, DESER=0x767E00, GETPARAM=0x14AF620,
             ISOWNER=0x14AFEE0, BOXFULL=0x14B0A10, BOXTRAYS=0x1409DD0, BOXPUT=0x1405DC0)
WORKS = [-3649155958940223884, 8471322688871833569, 662085162223576489, -2959445281291650514, 3395136078440054905,
         7367218347238350348, -886869737504863154, -8032426632815364214, -5380585129381493062, 9147596301971156685]


def w32(img, a):
    return struct.unpack_from('<I', img, a)[0]


def adrp_ldr(img, a):
    w = w32(img, a)
    assert w & 0x9F000000 == 0x90000000, hex(w)
    imm = ((w >> 29) & 3) | (((w >> 5) & 0x7FFFF) << 2)
    if imm & 0x100000:
        imm -= 0x200000
    page = (a & ~0xFFF) + (imm << 12)
    for k in range(1, 6):
        l = w32(img, a + 4 * k)
        if l & 0xFFC00000 == 0xF9400000 and (l >> 5) & 31 == w & 31:
            return page + ((l >> 10) & 0xFFF) * 8
    raise SystemExit('no ldr after adrp at %x' % a)


def ldr_off(img, a, rn):
    l = w32(img, a)
    assert l & 0xFFC00000 == 0xF9400000 and (l >> 5) & 31 == rn, (hex(a), hex(l))
    return ((l >> 10) & 0xFFF) * 8


NATIVES = dict(WORKGET='WorkGet', WORKSET='WorkSet', GETPARAM='PokePartyGetParam', ISOWNER='PokePartyIsOwner', BOXFULL='PokeBoxIsFull')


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


def facts(game):
    img, te, _ = C.load(game)
    simg, ste, _ = C.load('sword')
    f = {}
    for k, a in SWORD.items():
        if k in NATIVES:
            f[k] = native_fn(img, NATIVES[k])
            assert game != 'sword' or f[k] == a, (k, hex(f[k]))
        elif game == 'sword':
            f[k] = a
        else:
            n = C.RELOC.find(simg, ste, img, te, a)
            assert isinstance(n, int), (game, k, n)
            f[k] = n
            for o in range(0, 0x30, 4):
                x, y = w32(simg, a + o), w32(img, n + o)
                if (x >> 26) in (5, 0x25) or x & 0x9F000000 == 0x90000000:
                    continue
                assert x == y, (game, k, hex(o))
    io = f['ISOWNER']
    f['GOT_PARTY'] = adrp_ldr(img, io + 0x10)
    f['PARTY_A'] = ldr_off(img, io + 0x20, 8)
    f['PARTY_B'] = ldr_off(img, io + 0x38, 19)
    f['GOT_SAVE'] = adrp_ldr(img, io + 0x50)
    f['SAVE_STATUS'] = ldr_off(img, io + 0x5C, 8)
    bf = f['BOXFULL']
    assert adrp_ldr(img, bf + 0xC) == f['GOT_SAVE']
    f['SAVE_BOX'] = ldr_off(img, bf + 0x18, 8)
    gp = f['GETPARAM']
    assert adrp_ldr(img, gp + 0x14) == f['GOT_PARTY']
    assert w32(img, f['PARTY_ADD'] + 0x30) == 0x39422261 and w32(img, f['PARTY_ADD'] + 0x74) == 0x39022268
    assert w32(img, f['DESER']) == 0x91052022
    assert w32(img, f['BOXPUT'] + 0x10) == 0x52850A09 and w32(img, f['BOXPUT'] + 0x18) == 0x52802B0A and w32(img, f['BOXPUT'] + 0x28) == 0x91018121
    bt = f['BOXTRAYS']
    l = w32(img, bt + 0x88)
    assert l & 0xFFC003FF == 0x39400268, hex(l)
    f['BOX_TRAYS'] = (l >> 10) & 0xFFF
    f['BOX_LAYOUT'] = 0x50A60
    site = None
    for o in range(0, 0x160, 4):
        if w32(img, gp + o) >> 26 == 0x25 and C.bl_target(img, gp + o) == C.bl_target(img, gp + 0xB4) and o != 0xB4:
            site = gp + o
    assert site == gp + 0x108, hex(site or 0)
    f['SITE'] = site
    assert w32(img, C.bl_target(img, site) + 0x44) == 0x710132FF
    return f


_cfg = BC.cfg_header
EV = {}


def cfg_header(game, f, out):
    r = _cfg(game, f, out)
    e = EV[game]
    t = open(out).read().replace('#define HOOKS "', '#define HOOKS_BASE "')
    t += f'#define HOOKS "{os.path.join(HERE, "src", "hooks_swsh_ev.h")}"\n'
    t += f'#define EV_TABLE_PATH "{os.path.join(HERE, "data", "events_" + game + ".bin")}"\n'
    t += f'#define EV_STATE_OFF 0x{EV_STATE_OFF:x}\n#define EV_NWORKS {len(WORKS)}\n'
    t += '#define EV_WORKS_ASM ' + ' '.join(f'"  .quad {w}\\n"' for w in WORKS) + '\n'
    for k in ('WORKGET', 'WORKSET', 'PARTY_ADD', 'DESER', 'GOT_PARTY', 'PARTY_A', 'PARTY_B', 'GOT_SAVE', 'SAVE_STATUS', 'SAVE_BOX',
              'BOX_LAYOUT', 'BOX_TRAYS'):
        t += f'#define EV_{k} 0x{e[k]:x}\n'
    open(out, 'w').write(t)
    return r


BC.cfg_header = cfg_header


def pchtxt(bid, sections):
    out = [f'@nsobid-{bid}', '@flag offset_shift 0x100', '']
    for title, rows in sections:
        out.append(title)
        out.append('@enabled')
        out += [f'{r["addr"]:08X} {r["data"].upper()}' for r in rows]
        out.append('')
    out.append('@stop')
    return '\n'.join(out) + '\n'


def main():
    os.makedirs(A.out)
    rep = {}
    amx_out = None
    for game, g in U.GAMES.items():
        EV[game] = facts(game)
        f = BC.build(game, os.path.join(A.out, 'core'))
        rows = json.load(open(os.path.join(A.out, 'core', game, 'rows.json')))
        ev = [r for rs in rows['hooks'].values() for r in rs if '(EVENT)' in r['what']]
        old = [r for rs in rows['hooks'].values() for r in rs if '(EVENT)' not in r['what']]
        assert len(ev) == 1 and ev[0]['addr'] == EV[game]['SITE'], ev
        core = [r for r in rows['core'] if '(EVENT)' not in r['what']]
        stub = [r for r in rows['core'] if '(EVENT)' in r['what']]
        assert len(stub) == 1
        d = os.path.join(A.out, 'gen8_swsh', 'pcevents', g['tid'], 'exefs')
        os.makedirs(d)
        nso = open(os.path.join(A.out, 'core', game, 'subsdk9'), 'rb').read()
        open(os.path.join(d, 'subsdk9'), 'wb').write(nso)
        txt = pchtxt(g['bid'], [('LiveCore', core), ('PcEvents', stub + ev)])
        open(os.path.join(d, 'pcevents.pchtxt'), 'w').write(txt)
        json.dump({'old_hooks': old, 'facts': {k: hex(v) for k, v in EV[game].items()}, 'blob': f['blob'], 'place': {'common': hex(f['common_at']), 'stubs': [hex(x) for x in f['stubs_at']]}},
                  open(os.path.join(A.out, 'core', game, 'pcevents-facts.json'), 'w'), indent=1)
        src = os.path.join(A.work, 'extract', game, 'romfs', 'bin', 'script', 'amx', P.SCRIPT + '.amx')
        amx = Amx(src)
        notes = P.apply(amx)
        new = amx.build()
        if amx_out is None:
            amx_out = new
            bps = U.bps_make(amx.orig, new)
            open(os.path.join(A.out, 'gen8_swsh', 'pcevents', P.SCRIPT + '.amx.bps'), 'wb').write(bps)
        assert new == amx_out
        rep[game] = {'subsdk9_sha1': hashlib.sha1(nso).hexdigest(), 'pchtxt_sha1': hashlib.sha1(txt.encode()).hexdigest(),
                     'amx_source_sha1': hashlib.sha1(amx.orig).hexdigest(), 'amx_result_sha1': hashlib.sha1(new).hexdigest(),
                     'events': struct.unpack_from('<I', open(os.path.join(HERE, 'data', f'events_{game}.bin'), 'rb').read(), 8)[0],
                     'site': hex(EV[game]['SITE']), 'notes': notes}
    json.dump(rep, open(os.path.join(A.out, 'report.json'), 'w'), indent=1)
    print(json.dumps(rep, indent=1))


main()
