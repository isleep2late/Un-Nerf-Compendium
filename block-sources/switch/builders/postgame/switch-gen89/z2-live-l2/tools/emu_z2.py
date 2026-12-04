#!/usr/bin/env python3
"""emu_z2.py <coredir> <logdir> [game...] - host-side check of the native LIVE hooks (lane Z2). UNTESTED DRAFT.

Unicorn (AArch64, CPU only; no game, no OS, no ROM) runs the patched main's hooked BL, main's common routine and stub,
the subsdk9 module's dispatcher, handler and generator on synthetic memory, laid out as lane W5 did (main image with
the LIVE rows applied, the module, a decoy module, an rtld-like ModuleObject list). The original call is a Python
stand-in. Expected teams come from livegen.c compiled for the host (ctypes) with the same request and seed; the
records are read back by this file's own FlatBuffers reader (independent of the C writer).

Legends: Arceus: the stand-in for the map find returns a node for each EventEncount of the real poke_event_encount.bin
(retail and the POOL-built one), keyed by FNV-1a 64 of the name. Checked per lookup: Reverie (mut_*) names get a
substitute node whose record parses to the original entry with each member replaced by the generated member (Species,
Form, Gender -1, Nature, 4 moves mastered, IVs 31, GVs 10, NumPerfectIvs 0; every other field and string kept); one
GetPublicRand(-1) call per build; repeated lookups inside the cache time reuse the record with no draw; other names and
misses come back untouched with no draw; with the module absent the original result comes back.
Scarlet/Violet: the NATIVE trdata_array.bin is placed inside a synthetic RW heap region (svc QueryMemory emulated,
other regions around it, decoy copies of the carrier strings that no table references). Checked per trigger: the
carrier's six PokeDataBattle records parse back to the generated team (DevId, FormId 0, Item, Waza1-4, GemType = tera+2,
Seikaku = nature+1, Tokusei = 2+slot, IVs, EVs), Level and every other byte of the buffer unchanged, setseed gets fresh
values instead of the magic, the first trigger scans and later ones use the window; non-magic calls change nothing."""
import os, sys, json, struct, random, ctypes, subprocess, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); Z = os.path.dirname(HERE); SG = os.path.dirname(Z)
sys.path.insert(0, HERE)
import build_z2 as B
import mknso_z2 as MK
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_INTR
from unicorn.arm64_const import *

MAIN, OUR, DEC, HEAP, STACK, ARENA = 0x80000000, 0x90000000, 0x8F000000, 0xA0000000, 0xB0000000, 0xC0000000
def X(i): return UC_ARM64_REG_X0 + i if i < 29 else {29: UC_ARM64_REG_X29, 30: UC_ARM64_REG_X30}[i]
u16 = lambda b, o: struct.unpack_from('<H', b, o)[0]
u32 = lambda b, o: struct.unpack_from('<I', b, o)[0]
i32 = lambda b, o: struct.unpack_from('<i', b, o)[0]

LIB = None
def lib(build):
    global LIB
    if LIB is None:
        so = os.path.join(build, 'liblg_host.so')
        subprocess.run(['gcc', '-O1', '-shared', '-fPIC', '-o', so, os.path.join(B.LGDIR, 'livegen.c')], check=True)
        LIB = ctypes.CDLL(so); LIB.lg_generate.restype = ctypes.c_int
    return LIB

def gen(table, mode, theme, size, flags, seed):
    q = bytearray(36); q[0], q[1], q[2], q[3], q[4] = mode, theme, 0xFF, size, flags
    struct.pack_into('<I', q, 8, seed)
    out = ctypes.create_string_buffer(240)
    n = LIB.lg_generate(table, bytes(q), out, None, None)
    return n, [out.raw[40 * i:40 * i + 40] for i in range(max(n, 0))]

# ------------------------------------------------------------------ independent FlatBuffers reader
class FB:
    def __init__(s, mem, base=0): s.m, s.base = mem, base     # mem: bytes covering [base, base+len)
    def b(s, a, n): return s.m[a - s.base:a - s.base + n]
    def field(s, t, k):
        vt = t - i32(s.m, t - s.base); vl = u16(s.m, vt - s.base); vo = 4 + 2 * k
        if vo + 2 > vl: return None
        o = u16(s.m, vt - s.base + vo); return t + o if o else None
    def i32(s, t, k, d=0):
        f = s.field(t, k); return d if f is None else i32(s.m, f - s.base)
    def u16f(s, t, k, d=0):
        f = s.field(t, k); return d if f is None else u16(s.m, f - s.base)
    def u8f(s, t, k, d=0):
        f = s.field(t, k); return d if f is None else s.m[f - s.base]
    def sub(s, t, k):
        f = s.field(t, k); return None if f is None else f + u32(s.m, f - s.base)
    def str(s, t, k):
        a = s.sub(t, k)
        if a is None: return None
        n = u32(s.m, a - s.base); return bytes(s.b(a + 4, n))
    def vec(s, t, k):
        a = s.sub(t, k)
        if a is None: return []
        n = u32(s.m, a - s.base); return [a + 4 + 4 * i + u32(s.m, a + 4 + 4 * i - s.base) for i in range(n)]
    def root(s): return s.base + u32(s.m, 0)

EP_KIND = [0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 2, 2, 2, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1] + [0] * 13
def ep_read(fb, t):
    r = []
    for k, kd in enumerate(EP_KIND):
        r.append(fb.i32(t, k) if kd == 0 else (fb.u8f(t, k) if kd == 1 else (fb.str(t, k) or b'')))
    return r
def ee_read(fb, t):
    return {'name': fb.str(t, 0) or b'', 'f01': fb.str(t, 1) or b'', 'f02': fb.i32(t, 2), 'pokes': [ep_read(fb, p) for p in fb.vec(t, 3)]}
def ep_expect(orig, m):
    e = list(orig)
    e[0] = u16(m, 0); e[1] = m[38]; e[2] = -1; e[6] = 0 if m[21] == 0xFF else m[21]
    for k in range(4): e[18 + 2 * k] = u16(m, 6 + 2 * k); e[19 + 2 * k] = 1
    for k in range(6): e[26 + k] = m[25]; e[33 + k] = u16(m, 26)
    e[32] = 0
    return e


class Rig:
    def __init__(self, game, coredir, with_rows=True):
        self.game = game
        self.f = json.load(open(os.path.join(coredir, game, 'facts.json')))
        rows = json.load(open(os.path.join(coredir, game, 'rows.json')))
        img, te, bid = B.load(game)
        img = bytearray(img)
        R = list(rows['core']) + [r for b in rows['hooks'].values() for r in b]
        for r in R:
            a = int(r['addr'], 16); d = bytes.fromhex(r['patched'])
            assert img[a:a + len(d)].hex() == r['retail']
            img[a:a + len(d)] = d
        self.img = img
        u = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
        u.mem_map(MAIN, (len(img) + 0x400000) & ~0xFFF); u.mem_write(MAIN, bytes(img))
        nso = open(os.path.join(coredir, game, 'subsdk9'), 'rb').read()
        u.mem_map(OUR, MK.DATA_OFF + MK.DATA_SIZE)
        for i in range(3):
            fo, mo, sz = struct.unpack_from('<III', nso, 0x10 + 0x10 * i)
            u.mem_write(OUR + mo, nso[fo:fo + sz])
        u.mem_map(DEC, 0x10000); u.mem_map(HEAP, 0x1000000); u.mem_map(STACK, 0x100000); u.mem_map(0, 0x1000)
        self.u = u
        self.mainobj = MAIN + int(self.f['main_modobj'], 16) if isinstance(self.f['main_modobj'], str) else MAIN + self.f['main_modobj']
        self.ournode = OUR + MK.DATA_OFF; self.decnode = DEC + 0x5000
        self.link(True)
        self.heap = HEAP + 0x1000
        self.stand_in = {}
        self.clock = None
        u.hook_add(UC_HOOK_CODE, self._code, begin=MAIN, end=MAIN + len(img))
        self.table = open(os.path.join(B.LGDIR, 'tables', B.GAMES[game]['table'] + '.lgt'), 'rb').read()

    def link(self, with_ours):
        q = lambda a, v: self.u.mem_write(a, struct.pack('<Q', v))
        head = 0x800
        chain = [self.mainobj, self.decnode] + ([self.ournode] if with_ours else []) + [head]
        for a, b in zip(chain, chain[1:] + [self.mainobj]): q(a, b)
        q(self.mainobj + 0x20, MAIN); q(self.decnode + 0x20, DEC); q(self.ournode + 0x20, OUR); q(head + 0x20, 0x41414141)

    def alloc(self, n, data=None):
        a = self.heap; self.heap = (self.heap + n + 0xF) & ~0xF
        if data is not None: self.u.mem_write(a, bytes(data))
        return a

    def _code(self, u, addr, size, _):
        off = addr - MAIN
        if off in self.stand_in:
            self.stand_in[off](u)
            u.reg_write(UC_ARM64_REG_PC, u.reg_read(UC_ARM64_REG_X30))

    def _ours(self, u, addr, size, _):
        if self.clock is None: return
        w = struct.unpack('<I', u.mem_read(addr, 4))[0]
        if w & 0xFFFFFFE0 == 0xD53BE040:          # mrs xN, cntvct_el0 -> the rig's clock
            u.reg_write(X(w & 31), self.clock); u.reg_write(UC_ARM64_REG_PC, addr + 4)

    def state(self):
        return bytes(self.u.mem_read(OUR + MK.DATA_OFF + 0x200, 0x40))

    def call(self, site, regs):
        u = self.u; sp = STACK + 0x80000; saved = {}
        for i in range(31):
            v = regs.get(i, random.getrandbits(64)); u.reg_write(X(i), v); saved[i] = v
        u.reg_write(UC_ARM64_REG_SP, sp)
        ret = MAIN + site + 4
        u.reg_write(UC_ARM64_REG_X30, 0xDEAD0000)
        u.emu_start(MAIN + site, ret, timeout=0, count=400_000_000)
        assert u.reg_read(UC_ARM64_REG_PC) == ret, hex(u.reg_read(UC_ARM64_REG_PC))
        assert u.reg_read(UC_ARM64_REG_SP) == sp, 'sp'
        for i in range(19, 30):
            assert u.reg_read(X(i)) == saved[i], ('callee-saved', i)
        return u.reg_read(UC_ARM64_REG_X0)


def check_fn(res):
    def check(cond, what):
        res['checks'] += 1
        if not cond:
            res['fail'] += 1
            if len(res['cases']) < 50: res['cases'].append(what)
    return check


# ================================================================== Legends: Arceus
def run_pla(coredir, log, seeds):
    random.seed(1234)
    res = {'game': 'pla', 'checks': 0, 'fail': 0, 'cases': [], 'builds': 0, 'members': {1: 0, 2: 0, 3: 0}}
    check = check_fn(res)
    rig = Rig('pla', coredir); u = rig.u; f = rig.f
    T = rig.table
    rng = []
    def rngstub(u):
        check(u.reg_read(UC_ARM64_REG_X0) & 0xFFFFFFFF == 0xFFFFFFFF, 'GetPublicRand arg != -1')
        u.reg_write(UC_ARM64_REG_X0, rng.pop(0)); rig.ncalls += 1
    rig.ncalls = 0
    rig.stand_in[B.GAMES['pla']['rng_call']] = rngstub
    files = {'retail': f'{SG}/extract/pla/romfs/bin/pokemon/data/poke_event_encount.bin',
             'pool': f'{SG}/w6-livelua/out-20261202-w6-pool/layers/addons/legends-arceus/FACILITYHACKMONS/atmosphere/contents/01001F5010DFA000/romfs/bin/pokemon/data/poke_event_encount.bin'}
    rv = set(B.pla_hashes()[1])
    for tag, path in files.items():
        data = open(path, 'rb').read()
        base = rig.alloc(len(data) + 16, data)
        fbm = FB(data, base)
        root = fbm.root()
        ents = fbm.vec(root, 0)
        nodes = {}
        for e in ents:
            nm = fbm.str(e, 0).decode()
            h = B.fnv1a64(nm)
            node = rig.alloc(0x40, struct.pack('<QQQQ', 0, h, h, e) + bytes(32))
            nodes[h] = (node, e, nm)
        def find(u):
            k = struct.unpack('<Q', u.mem_read(u.reg_read(UC_ARM64_REG_X1), 8))[0]
            u.reg_write(UC_ARM64_REG_X0, nodes[k][0] if k in nodes else 0)
        rig.stand_in[B.GAMES['pla']['callee']] = find
        sites = [h['site'] for h in f['hooks']]
        rv_names = [(h, v) for h, v in nodes.items() if h in rv]
        other = [(h, v) for h, v in nodes.items() if h not in rv][:40]
        check(len(rv_names) == 208, f'{tag}: {len(rv_names)} Reverie names')
        rig.clock = 10_000_000_000
        if not getattr(rig, 'clock_hooked', 0):
            u.hook_add(UC_HOOK_CODE, rig._ours, begin=OUR, end=OUR + MK.TEXT_SIZE); rig.clock_hooked = 1
        keyp = rig.alloc(8)
        for rep in range(seeds):
            for h, (node, e, nm) in rv_names:
                site = sites[(rep + len(nm)) % len(sites)]
                seed = random.getrandbits(32); rng[:] = [seed]
                rig.clock += B.CACHE_TICKS + 1          # a new battle: past the cache time
                u.mem_write(keyp, struct.pack('<Q', h))
                c0 = rig.ncalls
                r = rig.call(site, {0: HEAP, 1: keyp})
                check(rig.ncalls == c0 + 1, f'{tag} {nm}: draws {rig.ncalls - c0}')
                check(r != node and OUR <= r < OUR + MK.DATA_OFF + MK.DATA_SIZE, f'{tag} {nm}: node not substituted')
                fn = bytes(u.mem_read(r, 0x20))
                check(fn[:0x18] == bytes(u.mem_read(node, 0x18)), f'{tag} {nm}: node head differs')
                rec = struct.unpack_from('<Q', fn, 0x18)[0]
                mem = bytes(u.mem_read(OUR + MK.DATA_OFF, MK.DATA_SIZE))
                fr = FB(mem, OUR + MK.DATA_OFF)
                got = ee_read(fr, rec); orig = ee_read(fbm, e)
                k = len(orig['pokes'])
                n, ms = gen(T, 0, 0xFF, k, 0, seed)
                res['members'][k] += 1
                check(n == k, f'{tag} {nm}: n {n} k {k}')
                check((got['name'], got['f01'], got['f02']) == (orig['name'], orig['f01'], orig['f02']), f'{tag} {nm}: header')
                check(len(got['pokes']) == k, f'{tag} {nm}: count')
                for i in range(min(k, len(got['pokes']))):
                    check(got['pokes'][i] == ep_expect(orig['pokes'][i], ms[i]), f'{tag} {nm} member {i}: fields')
                res['builds'] += 1
                # same name again inside the cache time (e.g. the presence check followed by the read): same record, no draw
                rig.clock += 1000
                c0 = rig.ncalls
                r2 = rig.call(sites[(rep + 1) % len(sites)], {0: HEAP, 1: keyp})
                check(r2 == r and rig.ncalls == c0, f'{tag} {nm}: cached lookup')
                ro = r + 0x40 - OUR - MK.DATA_OFF
                check(bytes(u.mem_read(OUR + MK.DATA_OFF, MK.DATA_SIZE))[ro:] == mem[ro:], f'{tag} {nm}: record changed on a cached lookup')
            for h, (node, e, nm) in other:
                u.mem_write(keyp, struct.pack('<Q', h)); c0 = rig.ncalls
                r = rig.call(sites[rep % len(sites)], {0: HEAP, 1: keyp})
                check(r == node and rig.ncalls == c0, f'{tag} {nm}: non-Reverie changed')
            u.mem_write(keyp, struct.pack('<Q', 0x1234567812345678)); c0 = rig.ncalls
            check(rig.call(sites[0], {0: HEAP, 1: keyp}) == 0 and rig.ncalls == c0, f'{tag}: miss changed')
        # module absent: the original result
        rig.link(False)
        h, (node, e, nm) = rv_names[0]
        u.mem_write(keyp, struct.pack('<Q', h)); c0 = rig.ncalls
        for s in sites:
            check(rig.call(s, {0: HEAP, 1: keyp}) == node and rig.ncalls == c0, f'{tag}: no-module path')
        rig.link(True)
    json.dump(res, open(os.path.join(log, 'emu-pla.json'), 'w'), indent=1)
    return res


# ================================================================== Scarlet / Violet
def sv_expect(buf, base, fb, t, ms, n):
    """the expected buffer: this file's own writer over a copy (fields in place, as the format stores them)"""
    b = bytearray(buf)
    def put(tt, k, v, size):
        a = fb.field(tt, k)
        if a is None: return
        struct.pack_into('<H' if size == 2 else '<I', b, a - base, v & (0xFFFF if size == 2 else 0xFFFFFFFF))
    for k in range(6):
        pk = fb.sub(t, 8 + k)
        if pk is None: continue
        if k >= n:
            put(pk, 0, 0, 2); continue
        m = ms[k]
        put(pk, 0, u16(m, 0), 2); put(pk, 1, 0, 2); put(pk, 3, u16(m, 14), 4)
        for w in range(4):
            ws = fb.sub(pk, 7 + w)
            if ws is not None: put(ws, 0, u16(m, 6 + 2 * w), 2)
        put(pk, 11, 0 if m[24] == 0xFF else m[24] + 2, 4)
        put(pk, 12, 0 if m[21] == 0xFF else m[21] + 1, 4)
        put(pk, 13, 2 if m[20] == 0xFF else 2 + m[20], 4)
        for fi, v in ((15, m[25]), (17, u16(m, 26))):
            ps = fb.sub(pk, fi)
            if ps is not None:
                for s in range(6): put(ps, s, v, 4)
    return bytes(b)

def sv_written(fb, t, ms, n):
    """what the game will read: every written field parses back to the generated member"""
    bad = []
    for k in range(6):
        pk = fb.sub(t, 8 + k)
        if k >= n:
            if fb.u16f(pk, 0) != 0: bad.append((k, 'devid'))
            continue
        m = ms[k]
        exp = [(fb.u16f(pk, 0), u16(m, 0)), (fb.u16f(pk, 1), 0), (fb.i32(pk, 3), u16(m, 14)),
               (fb.i32(pk, 11), 0 if m[24] == 0xFF else m[24] + 2), (fb.i32(pk, 12), 0 if m[21] == 0xFF else m[21] + 1),
               (fb.i32(pk, 13), 2 if m[20] == 0xFF else 2 + m[20])]
        exp += [(fb.u16f(fb.sub(pk, 7 + w), 0), u16(m, 6 + 2 * w)) for w in range(4)]
        exp += [(fb.i32(fb.sub(pk, 15), s), m[25]) for s in range(6)] + [(fb.i32(fb.sub(pk, 17), s), u16(m, 26)) for s in range(6)]
        for j, (a, e) in enumerate(exp):
            if a != e: bad.append((k, j, a, e))
    return bad

def run_sv(game, coredir, log, trd, seeds):
    random.seed(hashlib.sha1(game.encode()).digest())
    res = {'game': game, 'checks': 0, 'fail': 0, 'cases': [], 'builds': 0, 'scans': None}
    check = check_fn(res)
    rig = Rig(game, coredir); u = rig.u; f = rig.f
    T = rig.table
    data = open(trd, 'rb').read()
    # the heap region: 1 MB of noise + decoy copies of carrier strings (no table points at them) + the buffer
    REG = 0x800000
    u.mem_map(ARENA, REG)
    noise = bytes(random.getrandbits(8) for _ in range(0x100000))
    u.mem_write(ARENA, noise)
    car = [c['trid'] for c in f['carriers']]
    p = ARENA + 0x100000
    for t in car[:20]:
        s = t.encode(); u.mem_write(p, struct.pack('<I', len(s)) + s + b'\0'); p += (8 + len(s) + 3) & ~3
    base = ARENA + 0x200000 + 0x40
    u.mem_write(base, data)
    msz = (len(rig.img) + 0x400000) & ~0xFFF
    regions = [(0, MAIN, 0, 0), (MAIN, 0x4383000, 3, 5), (MAIN + 0x4383000, msz - 0x4383000, 4, 3), (OUR, MK.DATA_OFF, 3, 5), (OUR + MK.DATA_OFF, MK.DATA_SIZE, 4, 3), (ARENA - 0x1000000, 0x1000000, 0, 0),
               (ARENA, REG, 5, 3), (ARENA + REG, 0x1000000, 0, 0)]
    # (addr, size, type, perm): main as code (type 3 RX), ours, unmapped gaps (type 0), the heap (type 5 RW)
    def intr(u, intno, _):
        pc = u.reg_read(UC_ARM64_REG_PC)
        w = struct.unpack('<I', u.mem_read(pc - 4, 4))[0]
        assert w == 0xD40000C1, hex(w)
        a = u.reg_read(UC_ARM64_REG_X2); out = u.reg_read(UC_ARM64_REG_X0)
        rig.nq += 1
        for (ra, rs, ty, pm) in sorted(regions):
            if ra <= a < ra + rs:
                u.mem_write(out, struct.pack('<QQIIIIII', ra, rs, ty, 0, pm, 0, 0, 0)); break
        else:
            nxt = min([ra for (ra, rs, ty, pm) in regions if ra > a] + [1 << 39])
            u.mem_write(out, struct.pack('<QQIIIIII', a, nxt - a, 0, 0, 0, 0, 0, 0))
        u.reg_write(UC_ARM64_REG_X0, 0); u.reg_write(UC_ARM64_REG_X1, 0)
    rig.nq = 0
    u.hook_add(UC_HOOK_INTR, intr)
    seen = []
    def setseed(u):
        seen.append((u.reg_read(UC_ARM64_REG_X2), u.reg_read(UC_ARM64_REG_X3)))
    rig.stand_in[B.GAMES[game]['callee']] = setseed
    site = f['hooks'][0]['site']
    fbm = None
    rec = {}
    cur = bytes(u.mem_read(base, len(data)))
    fb0 = FB(cur, base)
    for t in fb0.vec(fb0.root(), 0):
        rec[(fb0.str(t, 0) or b'').decode()] = t
    check(all(c in rec for c in car), f'{game}: carriers missing from trdata')
    res['carriers'] = len(car)
    for rep in range(seeds):
        order = list(range(len(car))); random.shuffle(order)
        for o in order:
            t = rec[car[o]]; seed = random.getrandbits(32) | 1
            before = bytes(u.mem_read(base, len(data)))
            seen.clear()
            rig.call(site, {0: HEAP, 1: HEAP + 8, 2: B.SV_MAGIC, 3: (o << 32) | seed})
            after = bytes(u.mem_read(base, len(data)))
            fb = FB(after, base)
            n, ms = gen(T, 0, f['carriers'][o]['theme'], 6, 0, seed)
            check(n == 6, f'{game} {car[o]}: n {n}')
            bad = sv_written(fb, t, ms, n)
            check(not bad, f'{game} {car[o]}: {bad[:3]}')
            check(after == sv_expect(before, base, FB(before, base), t, ms, n), f'{game} {car[o]}: other bytes changed')
            lv = [FB(before, base).i32(FB(before, base).sub(t, 8 + k), 4) for k in range(6)]
            check(lv == [fb.i32(fb.sub(t, 8 + k), 4) for k in range(6)], f'{game} {car[o]}: level changed')
            check(len(seen) == 1 and seen[0][0] != B.SV_MAGIC, f'{game} {car[o]}: setseed got the magic')
            res['builds'] += 1
        if rep == 0:
            st = rig.state(); res['scans'] = u32(st, 0x18); res['queries_first_round'] = rig.nq
            check(u32(st, 0x18) == 1 and u32(st, 0x1C) == 0, f'{game}: scans {u32(st, 0x18)} fails {u32(st, 0x1C)}')
    # non-magic calls (the game's own math.randomseed): nothing changes, arguments passed through
    for k in range(200):
        a2, a3 = random.getrandbits(64), random.getrandbits(64)
        if a2 == B.SV_MAGIC: continue
        before = bytes(u.mem_read(base, len(data))); seen.clear()
        rig.call(site, {2: a2, 3: a3})
        check(seen == [(a2, a3)] and bytes(u.mem_read(base, len(data))) == before, f'{game}: non-magic call changed something')
    # an ordinal past the table: no write; the script RNG still re-seeded
    before = bytes(u.mem_read(base, len(data))); seen.clear()
    rig.call(site, {2: B.SV_MAGIC, 3: (len(car) + 5) << 32 | 7})
    check(bytes(u.mem_read(base, len(data))) == before and seen and seen[0][0] != B.SV_MAGIC, f'{game}: bad ordinal')
    # buffer moved (area reload): the window misses, a new scan finds it
    nb = ARENA + 0x500000 + 0x80
    u.mem_write(nb, bytes(u.mem_read(base, len(data)))); u.mem_write(base, bytes(len(data)))
    o = 0; t = rec[car[o]] - base + nb; seed = 99
    rig.call(site, {2: B.SV_MAGIC, 3: (o << 32) | seed})
    fb = FB(bytes(u.mem_read(nb, len(data))), nb)
    n, ms = gen(T, 0, f['carriers'][o]['theme'], 6, 0, seed)
    check(not sv_written(fb, t, ms, n), f'{game}: moved buffer not found')
    # module absent: original call only
    rig.link(False); seen.clear()
    before = bytes(u.mem_read(nb, len(data)))
    rig.call(site, {2: B.SV_MAGIC, 3: 5})
    check(seen == [(B.SV_MAGIC, 5)] and bytes(u.mem_read(nb, len(data))) == before, f'{game}: no-module path')
    rig.link(True)
    st = rig.state(); res['state'] = {'calls': u32(st, 4), 'builds': u32(st, 0x10), 'scans': u32(st, 0x18), 'scan_fail': u32(st, 0x1C)}
    json.dump(res, open(os.path.join(log, f'emu-{game}.json'), 'w'), indent=1)
    return res


if __name__ == '__main__':
    core, log = sys.argv[1], sys.argv[2]
    games = sys.argv[3:] or ['pla', 'scarlet', 'violet']
    os.makedirs(log, exist_ok=True); lib(core)
    seeds = int(os.environ.get('Z2_SEEDS', '5'))
    tot = 0
    for g in games:
        r = run_pla(core, log, seeds) if g == 'pla' else run_sv(g, core, log, os.path.join(Z, 'build', 'trd', f'{g}.trdata.bin'), seeds)
        print(g, 'checks', r['checks'], 'fail', r['fail'], r['cases'][:5])
        tot += r['fail']
    sys.exit(1 if tot else 0)
