#!/usr/bin/env python3
"""ref_model.py: step model of livegen.asm (SM83) over the same table blob, with the asm's arithmetic widths.

Each function below is one routine of livegen.asm (same name, same order of RNG draws, same 8/16/24/32-bit
widths: every intermediate is masked the way the SM83 registers/WRAM bytes hold it). It is generic over the
blob, so it also runs Gens 3-9 tables, but the asm only carries Gens 1-2 (no natures, abilities or tera there).
test_livegen.py compares its bytes with livegen.c for 10,000 seeds per Gen 1 and Gen 2 game.
"""
import struct

SP_REC, MV_REC, NONE = 28, 6, 0xFF
M8, M16, M24, M32 = 0xFF, 0xFFFF, 0xFFFFFF, 0xFFFFFFFF


def rd16(b, o):
    return b[o] | (b[o + 1] << 8)


class Gen:
    def __init__(self, tab, req):
        assert tab[:4] == b"LGT1"
        self.t, self.q = tab, req
        self.gen, self.flags, self.nt, self.iv = tab[4], tab[5], tab[6], tab[7]
        self.ev = rd16(tab, 8)
        self.nsp, self.nmv, self.ndmg = rd16(tab, 10), rd16(tab, 12), rd16(tab, 14)
        (self.osp, self.omv, self.ochart, self.ose, self.otid, self.oit, self.oab,
         self.oex) = struct.unpack_from("<8H", tab, 16)
        self.out = bytearray()
        self.used = []
        self.titems = []
        self.prim = [0] * 32
        self.mewtwo = self.mew = M16
        if self.flags & 128:
            self.mewtwo, self.mew = rd16(tab, self.oex), rd16(tab, self.oex + 2)

    # ── rng: xorshift32 on 4 WRAM bytes; rand_below = high word x n, high word of the 32-bit product ──
    def next32(self):
        x = self.s
        x ^= (x << 13) & M32
        x ^= x >> 17
        x ^= (x << 5) & M32
        self.s = x
        return x

    def rand_below(self, n):
        return (((self.next32() >> 16) * n) & M32) >> 16

    @staticmethod
    def jitter(key, i):
        h = (key ^ i) & M16
        h ^= (h << 7) & M16
        h ^= h >> 9
        h ^= (h << 8) & M16
        return (((h ^ (h >> 8)) & M8) * 41) >> 8

    def sp(self, i, f):
        return self.t[self.osp + i * SP_REC + f]

    def sp16(self, i, f):
        return rd16(self.t, self.osp + i * SP_REC + f)

    def mv(self, i, f):
        return self.t[self.omv + i * MV_REC + f]

    def eff(self, a, d):
        return self.t[self.ochart + a * self.nt + d]

    def se(self, t):
        return struct.unpack_from("<I", self.t, self.ose + 4 * t)[0]

    def has_type(self, i, t):
        return t != NONE and (self.sp(i, 2) == t or self.sp(i, 3) == t)

    def type_index(self, gid):
        if gid == NONE:
            return NONE
        for i in range(self.nt):
            if self.t[self.otid + i] == gid:
                return i
        return 0xFE

    def is_used(self, idx):
        sid = self.sp16(idx, 0)
        if idx in self.used or any(self.sp16(u, 0) == sid for u in self.used):
            return True  # by species id (forms); the asm compares indexes, the same for Gen 1-2 tables (ids unique)
        n = min(self.q[6], 6)
        return any(rd16(self.q, 12 + 2 * i) == sid for i in range(n))

    def mark_used(self, idx):
        if len(self.used) < 18:
            self.used.append(idx)

    def in_pool(self, i):
        if self.nomew and i in (self.mewtwo, self.mew):
            return False
        if self.pk == 0:
            return self.has_type(i, self.pt)
        if self.pk == 1:
            return not self.has_type(i, self.pt)
        return True

    def setup_pool(self):
        n = s = 0
        for i in range(self.nsp):
            if self.in_pool(i):
                n += 1
                s += 1 if self.sp(i, 12) & 0x80 else 0
        self.strong = s >= 12
        return n

    def scan(self, want):
        pos = k = 0
        for i in range(self.nsp):
            if pos >= self.win:
                break
            if not self.in_pool(i):
                continue
            if self.strong and not self.sp(i, 12) & 0x80:
                continue
            pos += 1
            if self.is_used(i):
                continue
            if self.role != NONE and (self.sp(i, 12) & 3) != self.role:
                continue
            if self.primcap and self.prim[self.sp(i, 2)] >= 2:
                continue
            if k == want:
                return i
            k += 1
        return k if want == M16 else M16

    def pick(self):
        k = self.scan(M16)
        if not k:
            return M16
        return self.scan(self.rand_below(k))

    def sel(self, pk, pt, nomew, win):
        self.pk, self.pt, self.nomew, self.win, self.role, self.primcap = pk, pt, nomew, win, NONE, 0

    # ── one member ──
    def base_value(self, spi, stab, mi):
        stat = self.sp(spi, 5) if self.mv(mi, 3) == 0 else self.sp(spi, 7)
        v = (self.mv(mi, 4) * stat) >> 1                     # 8x8 -> 16, >>1: 15 bits
        if self.mv(mi, 2) in stab:
            v += v >> 1                                       # <= 48768: 16 bits
        return v

    def jv(self, spi, stab, key, mi):
        return ((self.base_value(spi, stab, mi) * (236 + self.jitter(key, mi))) & M24) >> 8   # 16x16 -> 24, >>8

    def weak_to(self, a, ty):
        up = down = 0
        for d in ty:
            if d == NONE:
                continue
            c = self.eff(a, d)
            if c == 3:
                return False
            up += c == 1
            down += c == 2
        return up > down

    @staticmethod
    def popcnt(x):
        return bin(x & M32).count("1")

    def build_member(self, spi, shown, ty, stab, flags):
        o = bytearray(40)
        key = self.next32() >> 16
        role = self.sp(spi, 12) & 3
        cls = (1, 2, 3, 4)[role]
        alt = (0, 0, 4, 3)[role]
        status = M16
        for c in (cls, alt):
            if not c:
                break
            idxs = [mi for mi in range(self.ndmg, self.nmv) if self.mv(mi, 4) == c]
            if idxs:
                status = idxs[self.rand_below(min(len(idxs), 2))]
                break
        natt = 3 if status != M16 else 4
        weak = 0
        for a in range(self.nt):
            if self.weak_to(a, ty):
                weak |= 1 << a
        chosen = []
        usedt = cov = 0

        def take(mi):
            nonlocal usedt, cov
            chosen.append(mi)
            usedt |= 1 << self.mv(mi, 2)
            cov |= self.se(self.mv(mi, 2))

        for t in stab:
            if len(chosen) >= natt:
                break
            if t == NONE:
                continue
            best, bv = M16, 0
            for mi in range(self.ndmg):
                if self.mv(mi, 2) != t or mi in chosen:
                    continue
                v = self.jv(spi, stab, key, mi)
                if v > bv:
                    best, bv = mi, v
            if best != M16:
                take(best)
        while len(chosen) < natt:
            best, bs = M16, 0
            for mi in range(self.ndmg):
                t = self.mv(mi, 2)
                if mi in chosen or (usedt >> t) & 1:
                    continue
                g = self.se(t) & ~cov & M32
                s = (self.jv(spi, stab, key, mi) * (4 + self.popcnt(g) + self.popcnt(g & weak))) & M32
                if s > bs:
                    best, bs = mi, s
            if best == M16:
                break
            take(best)
        while len(chosen) < natt:
            best, bv = M16, 0
            for mi in range(self.ndmg):
                if mi in chosen:
                    continue
                v = self.jv(spi, stab, key, mi)
                if v > bv:
                    best, bv = mi, v
            if best == M16:
                break
            take(best)
        if status != M16:
            chosen.append(status)
        for mi in range(self.ndmg, self.nmv):
            if len(chosen) >= 4:
                break
            if mi not in chosen:
                chosen.append(mi)
        wp = ws = bw = 0
        bt = NONE
        atk, spa = self.sp(spi, 5), self.sp(spi, 7)
        for mi in chosen:
            c = self.mv(mi, 3)
            if c == 2:
                continue
            w = self.mv(mi, 4) * (atk if c == 0 else spa) * (3 if self.mv(mi, 2) in stab else 2)
            if c == 0:
                wp = max(wp, w)
            else:
                ws = max(ws, w)
            if w > bw:
                bw, bt = w, self.mv(mi, 2)
        physical = wp > ws or (wp == ws and atk >= spa)
        tid = self.t[self.otid:self.otid + self.nt]
        struct.pack_into("<HH", o, 0, self.sp16(shown, 0), self.sp16(spi, 0))
        o[4] = tid[ty[0]]
        o[5] = tid[ty[1] if ty[1] != NONE else ty[0]]
        for i in range(4):
            struct.pack_into("<H", o, 6 + 2 * i, rd16(self.t, self.omv + chosen[i] * MV_REC) if i < len(chosen) else 0)
        o[22], o[23], o[25] = role, flags, self.iv
        struct.pack_into("<H", o, 26, self.ev)
        o[38] = self.sp(shown, 13)
        o[21] = o[20] = o[24] = NONE
        if self.flags & 1:
            it = self.oit
            nh, nt, av = self.t[it], self.t[it + 1], self.t[it + 2]
            avid = rd16(self.t, it + 4 + 2 * av) if av != NONE else 0
            lim = 1 if self.q[4] & 2 else 2
            allatk = all(self.mv(mi, 3) != 2 for mi in chosen)
            excl = [rd16(self.q, 24 + 2 * z) for z in range(min(self.q[7], 6))]
            opts = []

            def consider(iid, av_ok=True):
                if not iid or iid in opts or not av_ok or iid in excl:
                    return
                if self.titems.count(iid) >= lim or len(opts) >= 24:
                    return
                opts.append(iid)
            for j in range(nh):
                iid = rd16(self.t, it + 4 + 2 * j)
                consider(iid, iid != avid or allatk)
            for t in stab:
                if t == NONE:
                    continue
                if not any(self.mv(mi, 3) != 2 and self.mv(mi, 2) == t for mi in chosen):
                    continue
                for y in range(2):
                    consider(rd16(self.t, it + 4 + 2 * (nh + nt) + 4 * t + 2 * y))
            for j in range(nt):
                iid = rd16(self.t, it + 4 + 2 * (nh + j))
                consider(iid, iid != avid or allatk)
            if opts:
                iid = opts[self.rand_below(min(len(opts), 4))]
                struct.pack_into("<H", o, 14, iid)
                if len(self.titems) < 6:
                    self.titems.append(iid)
        if self.flags & 4:
            np_, ns = self.t[self.oab], self.t[self.oab + 1]
            n = np_ if physical else ns
            if n:
                struct.pack_into("<H", o, 16, rd16(self.t, self.oab + 2 + 2 * ((0 if physical else np_) + self.rand_below(n))))
        elif self.flags & 2:
            own = [self.sp16(spi, 20 + 2 * i) for i in range(3)]
            n = sum(1 for x in own if x)
            if n:
                struct.pack_into("<H", o, 16, own[self.rand_below(n)])
        if self.flags & 2:
            struct.pack_into("<H", o, 18, self.sp16(spi, 14 if physical else 18))
            o[20] = self.sp(spi, 16 if physical else 17)
        if self.flags & 8:
            fast = self.sp(spi, 9) >= 70
            hi, lo = max(wp, ws), min(wp, ws)
            mixed = hi > 0 and lo * 5 >= hi * 3
            o[21] = ((11 if fast else 1) if physical else (14 if fast else 16)) if mixed else \
                ((13 if fast else 3) if physical else (10 if fast else 15))
        if self.flags & 16:
            if bt != NONE and role < 2 and self.popcnt(weak) < 4:
                tera = bt
            else:
                def score(t):
                    sc = 0
                    for a in range(self.nt):
                        c = self.eff(a, t)
                        if c == 1:
                            sc -= 3
                        if c >= 2:
                            sc += 1 + (2 if (weak >> a) & 1 else 0)
                    return sc + (1 if t == bt else 0)
                scores = [score(t) for t in range(self.nt)]
                bs = max(scores)
                bestt = scores.index(bs)
                owns = {self.mv(mi, 2) for mi in chosen if self.mv(mi, 3) != 2}
                near, ns_ = NONE, -1000
                for t in range(self.nt):
                    if t in owns and scores[t] >= bs - 2 and scores[t] > ns_:
                        near, ns_ = t, scores[t]
                tera = near if near != NONE else bestt
            o[24] = tid[tera]
        if flags & 1:
            lv = self.q[5] or 100
            for i, f in enumerate((4, 5, 6, 9, 7)):
                x = ((self.sp(spi, f) + 15) * 2 + 63) * lv          # <= 153765: 24 bits
                q = x // 100 + (lv + 10 if i == 0 else 5)
                struct.pack_into("<H", o, 28 + 2 * i, min(q, 999))
        self.out += o

    def own_member(self, idx, flags):
        t1, t2 = self.sp(idx, 2), self.sp(idx, 3)
        self.mark_used(idx)
        self.build_member(idx, idx, (t1, t2), (t1, t2, NONE), flags)

    def nmem(self):
        return len(self.out) // 40

    def generate(self, seed):
        q = self.q
        self.s = seed or 0x6C8E9CF5
        for _ in range(8):
            self.next32()
        size = q[3]
        if not 1 <= size <= 6:
            return -2
        theme = self.type_index(q[1])
        partner = self.type_index(q[2])
        if theme == 0xFE:
            return -2
        if partner == 0xFE:
            partner = NONE
        gen1d = bool(self.flags & 128 and q[4] & 1)
        if q[0] == 1:
            self.sel(2, NONE, False, 300)
            self.setup_pool()
            for _ in range(size):
                idx = self.pick()
                if idx == M16:
                    break
                self.own_member(idx, 0)
            return self.nmem()
        if theme != NONE:
            self.sel(0, theme, False, 30)
            pool = self.setup_pool()
            for i in range(size):
                self.role = (0, 0, 1, 1, 2, 3)[i]
                if not self.scan(M16):
                    for a in range(4):
                        self.role = a
                        if self.scan(M16):
                            break
                    else:
                        break
                idx = self.pick()
                self.own_member(idx, 4 if self.gen >= 2 and pool < 6 and self.sp(idx, 3) != NONE else 0)
            self.role = NONE
            if self.nmem() < size and gen1d:
                j = 0
                while self.nmem() < size and j < 6:
                    sprite = M16
                    for tier in range(3):
                        if sprite != M16:
                            break
                        if tier == 0:
                            self.sel(0, theme, True, M16)
                        elif tier == 1:
                            if partner == NONE or partner == theme:
                                continue
                            self.sel(0, partner, True, M16)
                        else:
                            self.sel(2, NONE, True, M16)
                        self.strong = False
                        if tier == 1:
                            el = [x for x in range(self.nsp) if self.in_pool(x) and not self.has_type(x, theme)
                                  and not self.is_used(x)]
                            if not el:
                                continue
                            sprite = el[self.rand_below(len(el))]
                        else:
                            sprite = self.pick()
                    base = self.mew if j & 1 else self.mewtwo
                    if sprite == M16:
                        sprite = base
                    st1, st2 = self.sp(sprite, 2), self.sp(sprite, 3)
                    if partner != NONE and partner != theme and self.has_type(sprite, partner):
                        other = partner
                    elif st1 != theme:
                        other = st1
                    elif st2 != NONE and st2 != theme:
                        other = st2
                    elif partner != theme:
                        other = partner
                    else:
                        other = NONE
                    self.mark_used(sprite)
                    self.build_member(base, sprite, (theme, other), (theme, other, NONE), 1)
                    j += 1
            elif self.nmem() < size:
                need = size - self.nmem()
                self.sel(1, theme, False, need + 4)
                self.setup_pool()
                for _ in range(need):
                    idx = self.pick()
                    if idx == M16:
                        break
                    t1, t2 = self.sp(idx, 2), self.sp(idx, 3)
                    self.mark_used(idx)
                    self.build_member(idx, idx, (t1, t2), (theme, t1, t2), 2)
            return self.nmem()
        n = 1 + self.rand_below(2) if gen1d else size
        n = min(n, size)
        self.sel(2, NONE, gen1d, 40)
        self.setup_pool()
        for _ in range(n):
            self.primcap = 1
            if not self.scan(M16):
                self.primcap = 0
            idx = self.pick()
            if idx == M16:
                break
            self.prim[self.sp(idx, 2)] += 1
            self.own_member(idx, 0)
        self.primcap = 0
        if gen1d:
            nr = self.t[self.oex + 4]
            riv = [rd16(self.t, self.oex + 5 + 2 * x) for x in range(nr)]
            usedp = 0
            for u in self.used[:self.nmem()]:
                usedp |= 1 << self.sp(u, 2)
            j = 0
            while self.nmem() < size and j < 6:
                free = [x for x in riv if not self.is_used(x)]
                sprite = free[self.rand_below(len(free))] if free else riv[self.rand_below(nr)]
                ft = [x for x in range(self.nt) if not (usedp >> x) & 1]
                a = ft[self.rand_below(len(ft))] if ft else self.rand_below(self.nt)
                usedp |= 1 << a
                nth = self.rand_below(self.nt - 1)
                b = nth if nth < a else nth + 1
                base = self.mew if j & 1 else self.mewtwo
                self.mark_used(sprite)
                self.build_member(base, sprite, (a, b), (a, b, NONE), 1)
                j += 1
        return self.nmem()


def generate(tab, req, seed):
    g = Gen(tab, req)
    n = g.generate(seed)
    return n, bytes(g.out)
