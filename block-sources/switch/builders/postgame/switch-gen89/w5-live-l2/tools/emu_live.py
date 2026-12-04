#!/usr/bin/env python3
"""emu_live.py <coredir> <logdir> [game...] - host-side check of the LIVE hooks (lane W5-switch-native). UNTESTED DRAFT.

Unicorn (AArch64, CPU only, no game, no OS) runs the patched main's hooked BL, main's common routine and stubs, and
the subsdk9 module's dispatcher, handlers and generator, on synthetic memory:
  - the clean main image with every LIVE row applied (core + hooks + clamp), mapped at MAIN;
  - the subsdk9 NSO mapped at OUR, a decoy module, and a ModuleObject list like rtld's (main -> decoy -> ours -> head);
  - the original BL target emulated by a Python stand-in (it fills the buffer with the baked records / returns the
    sheet object / leaves the FlatBuffers entry), the game's RNG as a synthetic xoroshiro128+ state behind main's
    GOT chain (SwSh, Let's Go) or a stand-in for Pml.Local.Random.GetValue (BDSP).
Expected bytes come from livegen.c compiled for the host (ctypes) with the same request and seed, packed by this
file's own record writers (independent of the C handlers). Also checked: callee-saved registers and sp unchanged,
the RNG advanced exactly once per generation, untouched ids and the no-module path leave the original result."""
import os, sys, json, struct, random, ctypes, subprocess, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_cfg as C
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE, UcError
from unicorn.arm64_const import *

MAIN, OUR, DEC, HEAP, STACK = 0x80000000, 0x90000000, 0x8F000000, 0xA0000000, 0xB0000000
REGS = [UC_ARM64_REG_X0 + i for i in range(29)] + [UC_ARM64_REG_X29, UC_ARM64_REG_X30]
def X(i): return UC_ARM64_REG_X0 + i if i < 29 else {29: UC_ARM64_REG_X29, 30: UC_ARM64_REG_X30}[i]

LIB = None
def lib(build):
    global LIB
    if LIB is None:
        so = os.path.join(build, 'liblg_host.so')
        subprocess.run(['gcc', '-O1', '-shared', '-fPIC', '-o', so, os.path.join(C.LGDIR, 'livegen.c')], check=True)
        LIB = ctypes.CDLL(so)
        LIB.lg_generate.restype = ctypes.c_int
    return LIB

def gen(table, mode, theme, size, flags, seed, exsp=(), exit_=()):
    q = bytearray(36)
    q[0], q[1], q[2], q[3], q[4] = mode, theme, 0xFF, size, flags
    q[6], q[7] = len(exsp), len(exit_)
    struct.pack_into('<I', q, 8, seed)
    for i, s in enumerate(exsp): struct.pack_into('<H', q, 12 + 2 * i, s)
    for i, s in enumerate(exit_): struct.pack_into('<H', q, 24 + 2 * i, s)
    out = ctypes.create_string_buffer(240)
    n = LIB.lg_generate(table, bytes(q), out, None, None)
    return n, [out.raw[40 * i:40 * i + 40] for i in range(max(n, 0))]

u16 = lambda b, o: struct.unpack_from('<H', b, o)[0]
IV31 = 31 | 31 << 5 | 31 << 10 | 31 << 15 | 31 << 20 | 31 << 25

# ------------------------------------------------------------------ independent record writers (expected bytes)
def swsh_rec(b, m):
    b = bytearray(b)
    if m[20] != 0xFF: b[0] = (b[0] & 0xCF) | (((m[20] + 1) & 3) << 4)
    b[1] = 0 if m[21] == 0xFF else m[21]
    ev = min(u16(m, 26), 252); b[2:8] = bytes([ev] * 6)
    struct.pack_into('<HHH', b, 0xC, u16(m, 0), 0, u16(m, 14))
    struct.pack_into('<4H', b, 0x12, *[u16(m, 6 + 2 * k) for k in range(4)])
    struct.pack_into('<I', b, 0x1C, IV31)
    return bytes(b)

def lgpe_rec(b, m):
    b = bytearray(b)
    b[1] = 0 if m[21] == 0xFF else m[21]
    av = min(u16(m, 26), 200); b[8:14] = bytes([av] * 6)
    struct.pack_into('<I', b, 0x10, IV31)
    struct.pack_into('<HHH', b, 0x18, u16(m, 0), 0, u16(m, 14))
    struct.pack_into('<4H', b, 0x20, *[u16(m, 6 + 2 * k) for k in range(4)])
    return bytes(b)

def bdsp_poke(b, m):
    b = bytearray(b)
    ab = u16(m, 16) or u16(m, 18)
    struct.pack_into('<HH', b, 0, u16(m, 0), 0); b[4] = 0
    b[7] = 0 if m[21] == 0xFF else m[21]
    struct.pack_into('<H', b, 8, ab)
    struct.pack_into('<4H', b, 0xA, *[u16(m, 6 + 2 * k) for k in range(4)])
    struct.pack_into('<H', b, 0x12, u16(m, 14))
    ev = min(u16(m, 26), 252)
    b[0x1C:0x22] = bytes([31] * 6); b[0x22:0x28] = bytes([ev] * 6)
    return bytes(b)

def bdsp_tower(b, m):
    b = bytearray(b)
    ab = u16(m, 16) or u16(m, 18)
    struct.pack_into('<I', b, 0x14, u16(m, 0)); struct.pack_into('<H', b, 0x18, 0); b[0x1A] = 0
    struct.pack_into('<II', b, 0x20, 0 if m[21] == 0xFF else m[21], ab)
    struct.pack_into('<4I', b, 0x28, *[u16(m, 6 + 2 * k) for k in range(4)])
    struct.pack_into('<H', b, 0x38, u16(m, 14))
    ev = min(u16(m, 26), 252)
    b[0x40:0x46] = bytes([31] * 6); b[0x46:0x4C] = bytes([ev] * 6)
    return bytes(b)

# FlatBuffers helpers (expected side)
def fb_field(buf, t, k):
    vt = t - struct.unpack_from('<i', buf, t)[0]; vl = u16(buf, vt); vo = 4 + 2 * k
    if vo + 2 > vl: return None
    o = u16(buf, vt + vo); return t + o if o else None
def fb_put(buf, t, k, v):
    f = fb_field(buf, t, k)
    if f is not None: struct.pack_into('<I', buf, f, v & 0xFFFFFFFF)
def fb_sub(buf, t, k):
    f = fb_field(buf, t, k)
    return None if f is None else f + struct.unpack_from('<I', buf, f)[0]

def table_types(tab):
    nsp, osp, otid = u16(tab, 10), u16(tab, 16), u16(tab, 24)
    d = {}
    for i in range(nsp):
        r = osp + 28 * i
        m = 1 << tab[otid + tab[r + 2]]
        if tab[r + 3] != 0xFF: m |= 1 << tab[otid + tab[r + 3]]
        d[u16(tab, r)] = m
    return d


class Rig:
    def __init__(self, game, coredir, rows_sel):
        self.game = game
        self.f = json.load(open(os.path.join(coredir, game, 'facts.json')))
        rows = json.load(open(os.path.join(coredir, game, 'rows.json')))
        img, te, bid = C.load(game)
        img = bytearray(img)
        R = list(rows['core']) + [r for b in rows['hooks'].values() for r in b] + list(rows['clamp'])
        for r in R:
            d = bytes.fromhex(r['data']); assert img[r['addr']:r['addr'] + len(d)].hex() == r['retail']
            img[r['addr']:r['addr'] + len(d)] = d
        self.img = img
        u = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
        msz = (len(img) + 0x400000) & ~0xFFF
        u.mem_map(MAIN, msz); u.mem_write(MAIN, bytes(img))
        nso = open(os.path.join(coredir, game, 'subsdk9'), 'rb').read()
        u.mem_map(OUR, C.MODULE_SIZE)
        for i in range(3):
            fo, mo, sz = struct.unpack_from('<III', nso, 0x10 + 0x10 * i)
            u.mem_write(OUR + mo, nso[fo:fo + sz])
        u.mem_map(DEC, 0x10000); u.mem_map(HEAP, 0x4000000); u.mem_map(STACK, 0x100000)
        u.mem_map(0, 0x1000)  # "head" sentinel lives in a page like rtld's data
        self.u = u
        self.mainobj = MAIN + self.f['main_modobj']
        self.ournode = OUR + C.DATA_OFF
        self.decnode = DEC + 0x5000
        self.link(True)
        self.heap = HEAP + 0x1000
        self.stand_in = {}
        u.hook_add(UC_HOOK_CODE, self._code)
        self.table = open(os.path.join(C.LGDIR, 'tables', C.GAMES[game]['table'] + '.lgt'), 'rb').read()
        self.rng_vals = []
        self.ncalls = 0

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

    def xoro_setup(self):
        r = self.f['rng']
        g = self.alloc(8); obj = self.alloc(0x200); st = self.alloc(16)
        s0, s1 = random.getrandbits(64) | 1, random.getrandbits(64)
        self.u.mem_write(MAIN + r['got'], struct.pack('<Q', g))
        self.u.mem_write(g, struct.pack('<Q', obj))
        self.u.mem_write(obj + r['off'], struct.pack('<Q', st))
        self.u.mem_write(st, struct.pack('<QQ', s0, s1))
        self.st = st

    def next_seed(self):
        """the seed the hook must draw next (and the state after it)"""
        if self.f['rng']['kind'] == 'xoroshiro':
            s0, s1 = struct.unpack('<QQ', self.u.mem_read(self.st, 16))
            return (s0 + s1) & 0xFFFFFFFF
        return self.rng_vals[0]

    def xoro_step_expected(self, s0, s1):
        M = (1 << 64) - 1
        s1 ^= s0
        return ((((s0 << 24) | (s0 >> 40)) & M) ^ s1 ^ ((s1 << 16) & M)), (((s1 << 37) | (s1 >> 27)) & M)

    def call(self, site, regs):
        u = self.u
        sp = STACK + 0x80000
        saved = {}
        for i in range(31):
            v = regs.get(i, random.getrandbits(64))
            u.reg_write(X(i), v); saved[i] = v
        u.reg_write(UC_ARM64_REG_SP, sp)
        ret = MAIN + site + 4
        u.reg_write(UC_ARM64_REG_X30, 0xDEAD0000)
        u.emu_start(MAIN + site, ret, timeout=0, count=50_000_000)
        assert u.reg_read(UC_ARM64_REG_PC) == ret, hex(u.reg_read(UC_ARM64_REG_PC))
        assert u.reg_read(UC_ARM64_REG_SP) == sp, 'sp'
        for i in range(19, 30):
            assert u.reg_read(X(i)) == saved[i], ('callee-saved', i)
        return u.reg_read(UC_ARM64_REG_X0)


def run_game(game, coredir, log):
    random.seed(hashlib.sha1(game.encode()).digest())
    rig = Rig(game, coredir, None)
    fam = C.GAMES[game]['fam']
    f = rig.f
    H = {h['name']: (h['site'], h['target']) for h in f['hooks']}
    keys, themes = f['leaders'], f['themes']
    first = C.GAMES[game]['rm_first']; per = C.N_TIERS * C.N_TEAMS
    res = {'game': game, 'checks': 0, 'fail': 0, 'cases': []}
    def check(cond, what):
        res['checks'] += 1
        if not cond:
            res['fail'] += 1; res['cases'].append(what)
    if f['rng']['kind'] == 'xoroshiro':
        rig.xoro_setup()
    else:
        def rngstub(u):
            u.reg_write(UC_ARM64_REG_X0, rig.rng_vals.pop(0)); rig.ncalls += 1
        rig.stand_in[f['rng']['fn']] = rngstub
    T = rig.table
    # ------------------------------------------------------------ REMATCH
    site, tgt = H['REMATCH']
    recsz = {'swsh': 0x20, 'lgpe': 0x28}.get(fam)
    ids = [first + k * per + t * C.N_TEAMS + j for k in range(len(keys)) for t in range(C.N_TIERS) for j in (0, 7)]
    ids += [5, first - 1, first + per * len(keys)]          # retail / out-of-range ids: untouched
    for rep, tid in enumerate(ids * 3):
        live = first <= tid < first + per * len(keys)
        if fam in ('swsh', 'lgpe'):
            baked = bytes(random.getrandbits(8) for _ in range(6 * recsz))
            lvl = random.choice([100, 150, 200, 250, 255])
            baked = bytearray(baked)
            lvo = 0xA if fam == 'swsh' else 0x16
            for k in range(6): struct.pack_into('<H', baked, recsz * k + lvo, lvl)
            buf = rig.alloc(6 * recsz)
            def standin(u, baked=bytes(baked)):
                u.mem_write(u.reg_read(UC_ARM64_REG_X0), baked)
            rig.stand_in[tgt] = standin
            seed = rig.next_seed() if live else None
            if f['rng']['kind'] == 'xoroshiro':
                s0, s1 = struct.unpack('<QQ', rig.u.mem_read(rig.st, 16))
            rig.call(site, {0: buf, 1: HEAP, 2: tid})
            got = bytes(rig.u.mem_read(buf, 6 * recsz))
            if not live:
                check(got == bytes(baked), f'{game} id {tid}: retail id changed')
                if f['rng']['kind'] == 'xoroshiro':
                    check(struct.unpack('<QQ', rig.u.mem_read(rig.st, 16)) == (s0, s1), 'rng moved on a retail id')
                continue
            k = (tid - first) // per
            n, ms = gen(T, 0, themes[k], 6, 0, seed)
            exp = bytearray(baked)
            for i, m in enumerate(ms[:6]):
                o = recsz * i
                exp[o:o + recsz] = (swsh_rec if fam == 'swsh' else lgpe_rec)(exp[o:o + recsz], m)
                if fam == 'swsh': struct.pack_into('<H', exp, o + 0xA, lvl)
            check(n == 6, f'{game} id {tid}: n={n}')
            check(got == bytes(exp), f'{game} id {tid} seed {seed:#x}: party differs')
            if f['rng']['kind'] == 'xoroshiro':
                check(struct.unpack('<QQ', rig.u.mem_read(rig.st, 16)) == rig.xoro_step_expected(s0, s1), 'rng step')
        else:  # bdsp: GetTrainerPoke returns the sheet object
            obj = rig.alloc(0x14 + 0x28 * 6 + 8)
            base = bytearray(random.getrandbits(8) for _ in range(0x14 + 0x28 * 6))
            rig.u.mem_write(obj, bytes(base))
            def standin(u, obj=obj): u.reg_write(UC_ARM64_REG_X0, obj)
            rig.stand_in[tgt] = standin
            v = random.getrandbits(32); rig.rng_vals = [v]; c0 = rig.ncalls
            r0 = rig.call(site, {0: tid, 1: 0})
            got = bytes(rig.u.mem_read(obj, len(base)))
            check(r0 == obj, 'return value')
            if not live:
                check(got == bytes(base), f'{game} id {tid}: retail id changed'); check(rig.ncalls == c0, 'rng on retail id')
                continue
            k = (tid - first) // per
            n, ms = gen(T, 0, themes[k], 6, 0, v)
            exp = bytearray(base)
            for i, m in enumerate(ms[:6]):
                o = 0x14 + 0x28 * i
                exp[o:o + 0x28] = bdsp_poke(exp[o:o + 0x28], m)
            check(n == 6 and rig.ncalls == c0 + 1, f'{game} id {tid}: n={n}')
            check(got == bytes(exp), f'{game} id {tid}: party differs')
    # no subsdk9 in the module list: the original call runs, nothing else
    rig.link(False)
    tid = first + 3
    if fam in ('swsh', 'lgpe'):
        buf = rig.alloc(6 * recsz); baked = bytes(random.getrandbits(8) for _ in range(6 * recsz))
        rig.stand_in[tgt] = lambda u, baked=baked: u.mem_write(u.reg_read(UC_ARM64_REG_X0), baked)
        rig.call(site, {0: buf, 1: HEAP, 2: tid})
        check(bytes(rig.u.mem_read(buf, 6 * recsz)) == baked, 'no-module path changed the party')
    else:
        obj = rig.alloc(0x200); rig.u.mem_write(obj, bytes(0x200)); rig.stand_in[tgt] = lambda u, obj=obj: u.reg_write(UC_ARM64_REG_X0, obj)
        check(rig.call(site, {0: tid}) == obj and bytes(rig.u.mem_read(obj, 0x200)) == bytes(0x200), 'no-module path')
    rig.link(True)
    # ------------------------------------------------------------ facilities
    ring = []
    def ring_req():
        return [r[0] for r in ring], [r[1] for r in ring]
    def ring_add(m):
        ring.append((u16(m, 0), u16(m, 14)))
        if len(ring) > 5: ring.pop(0)
    if fam == 'swsh':
        live_tab = open(os.path.join(coredir, game, 'battle_tower_poke_table.live.bin'), 'rb').read()
        tb = rig.alloc(len(live_tab), live_tab)
        site, tgt = H['TOWER']
        rig.stand_in[tgt] = lambda u: None
        nset = struct.unpack_from('<I', live_tab, 20)[0]
        mirror = bytearray(live_tab)
        for rep in range(40):
            e = random.randrange(nset)
            p = 20 + 4 + 4 * e; t = p + struct.unpack_from('<I', live_tab, p)[0]
            seed = rig.next_seed(); sp_, it_ = ring_req()
            rig.call(site, {0: HEAP, 1: tb + t, 2: HEAP + 0x100})
            n, ms = gen(T, 1, 0xFF, 1, 2, seed, sp_, it_)
            m = ms[0]
            fb_put(mirror, t, 10, u16(m, 0)); fb_put(mirror, t, 7, 0); fb_put(mirror, t, 9, u16(m, 14))
            if m[21] != 0xFF: fb_put(mirror, t, 13, m[21])
            for k in range(15, 21): fb_put(mirror, t, k, 31)
            for k in range(4): fb_put(mirror, t, 22 + k, u16(m, 6 + 2 * k))
            ring_add(m)
            check(n == 1 and u16(m, 0) not in sp_ and (u16(m, 14) == 0 or u16(m, 14) not in it_), 'tower exclusions')
            check(bytes(rig.u.mem_read(tb, len(live_tab))) == bytes(mirror), f'{game} tower set {e} differs')
        # Restricted Sparring: the real fb_pokemon.bin of the FACILITYHACKMONS add-on
        tidd = C.GAMES[game]['tid']
        kp = os.path.join(C.SG, 'swsh-q8', 'out-20261202-q8b', 'layers', 'addons', game, 'FACILITYHACKMONS', 'atmosphere',
                          'contents', tidd, 'romfs', 'bin', 'appli', 'kumite', 'bin', 'fb_pokemon.bin')
        kb = open(kp, 'rb').read()
        kbuf = rig.alloc(len(kb), kb); mirror = bytearray(kb)
        root = struct.unpack_from('<I', kb, 0)[0]
        types = table_types(T)
        v = fb_sub(kb, root, 0); nent = struct.unpack_from('<I', kb, v)[0]
        def entry(buf, i):
            vv = fb_sub(buf, root, 0); w = vv + 4 + 4 * i; w += struct.unpack_from('<I', buf, w)[0]
            return fb_sub(buf, w, 0)
        def species(buf, i): return struct.unpack_from('<I', buf, fb_field(buf, entry(buf, i), 5))[0]
        K = f['kumite']
        for rep in range(12):
            ty = random.randrange(18)
            pool = [i for i in range(nent) if types.get(species(mirror, i), 0) >> ty & 1]
            if not pool: continue
            random.shuffle(pool)
            cur = random.randrange(len(pool)); cnt = random.choice([1, 2, 3, 6])
            obj = rig.alloc(0x600)
            pv = rig.alloc(2 * len(pool), struct.pack(f'<{len(pool)}H', *pool))
            rig.u.mem_write(obj + K['root'], struct.pack('<Q', kbuf + root))
            kk = {k2: (int(v2, 16) if isinstance(v2, str) else v2) for k2, v2 in K.items()}
            rig.u.mem_write(obj + kk['pool_b'], struct.pack('<QQ', pv, pv + 2 * len(pool)))
            rig.u.mem_write(obj + kk['cursor'], struct.pack('<I', cur))
            hk = 'KUMITE_A' if rep % 2 == 0 else 'KUMITE_B'
            site, tgt = H[hk]; rig.stand_in[tgt] = lambda u: None
            # expected: theme = lowest type shared by every pool entry (as the table knows them)
            mask = 0xFFFFFFFF
            for i in pool:
                m_ = types.get(species(mirror, i), 0)
                if m_: mask &= m_
            theme = next((b for b in range(32) if mask >> b & 1), 0xFF) if mask and mask != 0xFFFFFFFF else 0xFF
            seeds = []
            for k in range(min(len(pool), 64)):
                i = pool[(cur + k) % len(pool)]
                t = entry(mirror, i)
                if f['rng']['kind'] == 'xoroshiro':
                    s0, s1 = struct.unpack('<QQ', rig.u.mem_read(rig.st, 16))
                seeds.append(None)
            # run, then replay the RNG to rebuild the expected bytes
            st0 = bytes(rig.u.mem_read(rig.st, 16))
            rig.call(site, {0: obj, 1: cnt})
            s0, s1 = struct.unpack('<QQ', st0)
            for k in range(min(len(pool), 64)):
                i = pool[(cur + k) % len(pool)]; t = entry(mirror, i)
                seed = (s0 + s1) & 0xFFFFFFFF; s0, s1 = rig.xoro_step_expected(s0, s1)
                sp_, it_ = ring_req()
                n, ms = gen(T, 1 if theme == 0xFF else 0, theme, 1, 2, seed, sp_, it_)
                if n < 1: continue
                m = ms[0]
                fb_put(mirror, t, 5, u16(m, 0)); fb_put(mirror, t, 1, 0); fb_put(mirror, t, 4, u16(m, 14))
                if m[21] != 0xFF: fb_put(mirror, t, 6, m[21])
                s = fb_sub(mirror, t, 9)
                if s is not None:
                    for k2 in range(4): fb_put(mirror, s, k2, u16(m, 6 + 2 * k2))
                s = fb_sub(mirror, t, 3)
                if s is not None:
                    for k2 in range(6): fb_put(mirror, s, k2, 31)
                ring_add(m)
                check(theme == 0xFF or (types.get(u16(m, 0), 0) >> theme & 1), 'sparring set off the chosen type')
            check(bytes(rig.u.mem_read(kbuf, len(kb))) == bytes(mirror), f'{game} sparring pool type {ty} differs')
            check(struct.unpack('<QQ', rig.u.mem_read(rig.st, 16)) == (s0, s1), 'sparring rng draws')
    if fam == 'bdsp':
        for rep in range(40):
            hk = 'TOWER%d' % (rep % 4)
            site, tgt = H[hk]; rig.stand_in[tgt] = lambda u: None
            obj = rig.alloc(0x50); base = bytes(random.getrandbits(8) for _ in range(0x50)); rig.u.mem_write(obj, base)
            v = random.getrandbits(32); rig.rng_vals = [v]
            sp_, it_ = ring_req()
            rig.call(site, {0: HEAP, 1: obj, 2: 0})
            n, ms = gen(T, 1, 0xFF, 1, 2, v, sp_, it_)
            exp = bdsp_tower(base, ms[0]); ring_add(ms[0])
            check(bytes(rig.u.mem_read(obj, 0x50)) == exp, f'{game} tower {hk} differs')
    # the state page shows the module ran
    calls = struct.unpack('<I', rig.u.mem_read(OUR + C.DATA_OFF + 0x200 + 4, 4))[0]
    check(calls > 0, 'state page untouched')
    res['hook_calls'] = calls
    log.write(json.dumps(res) + '\n')
    print(game, 'checks', res['checks'], 'fail', res['fail'], res['cases'][:5])
    return res


if __name__ == '__main__':
    coredir, logdir = sys.argv[1], sys.argv[2]
    lib(coredir)
    os.makedirs(logdir, exist_ok=True)
    tot = 0
    with open(os.path.join(logdir, 'emu_live.jsonl'), 'w') as log:
        for g in (sys.argv[3:] or list(C.GAMES)):
            tot += run_game(g, coredir, log)['fail']
    print('TOTAL FAIL', tot)
    sys.exit(1 if tot else 0)
