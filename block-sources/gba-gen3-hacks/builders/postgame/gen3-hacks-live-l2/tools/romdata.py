"""UNTESTED DRAFT (2026-12-02, lane K3-gen3-hacks-live). Read a Gen 3 hack's own data tables from its ROM, by signature,
for the live generator's per-hack table (gen_tables_hack.py):
  species   base stats, types, own abilities (slot fields found by known species), evolutions (array or pointer form,
            found by Bulbasaur -> Ivysaur -> Venusaur), names
  moves     power, type, accuracy, category (physical/special split field when the hack has one), priority: every
            field is found by a bit-level search of the move record against known moves (byte fields, bitfields)
  items     names -> ids;  abilities  names -> ids;  types  ids from known species' types
Name -> id maps come from the hack's own name tables (FireRed family, found here) or from the lanes' readers (Emerald
family: lane X2's x2gen.Ids, lane X3/K1's x3data.XData), which read the same hack ROM. Nothing is written to a ROM.
Every result carries a `how` line saying where it was read."""
import os
import re
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(LIVE, "em", "tools"))
import g3text  # noqa: E402

GBA = 0x08000000
EVOS_MAX = 10


def norm(s):
    return re.sub(r"[^A-Z0-9]", "", str(s).upper().replace("É", "E").replace("♀", "F").replace("♂", "M"))


def word_counts(rom):
    w = np.frombuffer(rom[:len(rom) // 4 * 4], dtype="<u4")
    w = w[(w >= GBA) & (w < GBA + len(rom))]
    u, c = np.unique(w, return_counts=True)
    return dict(zip(u.tolist(), c.tolist()))


# ------------------------------------------------------------------ species base stats
KNOWN_STATS = [(1, [45, 49, 49, 45, 65, 65]), (2, [60, 62, 63, 60, 80, 80]), (3, [80, 82, 83, 80, 100, 100]),
               (4, [39, 52, 43, 65, 60, 50]), (7, [44, 48, 65, 43, 50, 64]), (10, [45, 30, 35, 45, 20, 20]),
               (11, [50, 20, 55, 30, 25, 25]), (129, [20, 10, 55, 80, 15, 20]), (150, [106, 110, 90, 130, 154, 90]),
               (151, [100] * 6), (143, [160, 110, 65, 30, 65, 110])]


def species_table(rom, R):
    """(base, stride, how): anchored on each known species' 6 stat bytes, the other known species checked at every
    stride; the table whose address code refers to wins."""
    votes = {}
    for sa, va in KNOWN_STATS:
        if va == [100] * 6:
            continue
        st = 0
        hits = 0
        while hits < 64:
            i = rom.find(bytes(va), st)
            if i < 0:
                break
            hits += 1
            for s in range(24, 400, 4):
                b = i - sa * s
                if b < 0:
                    continue
                who = {sa}
                for sb, vb in KNOWN_STATS:
                    j = b + sb * s
                    if sb != sa and rom[j:j + 6] == bytes(vb):
                        who.add(sb)
                if len(who) >= 2:
                    votes.setdefault((b, s), set()).update(who)
            st = i + 1
    if not votes:
        return None
    best = sorted(votes.items(), key=lambda kv: (-(R.get(GBA + kv[0][0], 0) > 0), -len(kv[1]), kv[0][0]))[0]
    (b, s), who = best
    return b, s, "base stats of national %s at stride %d, table 0x%08X referenced %d times" % (
        sorted(who), s, GBA + b, R.get(GBA + b, 0))


# ------------------------------------------------------------------ name tables
def names_inline(rom, R, first, second, count, i0=1, smin=8, smax=400):
    """{id: name} of an inline name table (entry i0 = `first`); the copy whose id-0 address is referenced wins."""
    cands = []
    for a in (first, first.upper()):
        ea = g3text.enc(a)
        p = rom.find(ea)
        while p >= 0:
            for s in range(smin, smax):
                dd = g3text.dec(rom, p + s, 20)
                if dd[:1] not in (" ", "") and norm(dd) == norm(second):
                    base = p - s * i0
                    cands.append((R.get(GBA + base, 0), base, s))
                    break
            p = rom.find(ea, p + 1)
    if not cands:
        return None, None
    cands.sort(key=lambda c: (-c[0], -c[1]))
    refs, base, s = cands[0]
    out = {}
    for i in range(count):
        o = base + s * i
        if o < 0 or o + 2 > len(rom):
            break
        out[i] = g3text.dec(rom, o, min(s, 20))
    return out, "inline names 0x%08X stride %d (id-0 address referenced %d times)" % (GBA + base, s, refs)


# ------------------------------------------------------------------ bit-level field search
def bitfield(x, b, w, signed=False):
    v = (x >> b) & ((1 << w) - 1)
    if signed and v >= 1 << (w - 1):
        v -= 1 << w
    return v


def find_field(recs, tests, widths, nbits, signed=False, need=0.85, classes=None, values=None):
    """recs: {id: int}. tests: {id: value} exact; classes: list of sets of ids that share one value, distinct between
    sets; values: {class index: required value}. Returns (bit, width, score) or None."""
    best = None
    for w in widths:
        for b in range(0, nbits - w + 1):
            if tests:
                hit = sum(1 for i, v in tests.items() if i in recs and bitfield(recs[i], b, w, signed) == v)
                tot = sum(1 for i in tests if i in recs)
                sc = hit / max(tot, 1)
                if sc < need:
                    continue
            else:
                sc = 1.0
            if classes:
                vals = []
                ok = True
                for ci, cl in enumerate(classes):
                    vs = [bitfield(recs[i], b, w, signed) for i in cl if i in recs]
                    if not vs:
                        continue
                    top = max(set(vs), key=vs.count)
                    if vs.count(top) < max(1, int(0.75 * len(vs) + 0.5)):
                        ok = False
                        break
                    if values and ci in values and values[ci] is not None and top != values[ci]:
                        ok = False
                        break
                    vals.append(top)
                if not ok or len(set(vals)) != len(vals):
                    continue
            if best is None or sc > best[2] or (sc == best[2] and w < best[1]):
                best = (b, w, sc)
    return best


# vanilla move ids (all these hacks keep ids 1-354)
MV_POWER = {1: 40, 2: 50, 3: 15, 4: 18, 5: 80, 6: 40, 7: 75, 8: 75, 9: 75, 10: 40, 52: 40, 55: 40, 63: 150, 89: 100,
            94: 90, 98: 40, 129: 60, 14: 0, 45: 0, 86: 0}
MV_ACC = {1: 100, 2: 100, 3: 85, 4: 85, 5: 85, 6: 100, 7: 100, 10: 100, 95: 60, 87: 70, 126: 85, 89: 100}
MV_PRIO = {1: 0, 52: 0, 98: 1, 183: 1, 233: -1, 89: 0, 10: 0}
MV_CAT_CLASSES = [{1, 2, 7, 10, 89}, {52, 55, 53, 94, 85}, {14, 45, 86, 95}]   # physical, special, status
MV_TYPE_CLASSES = {"Normal": {1, 3, 4, 5, 10, 63, 98, 129}, "Fire": {7, 52, 53, 126}, "Ice": {8, 58, 59},
                   "Electric": {9, 85, 86, 87}, "Water": {55, 56, 57}, "Fighting": {2}, "Ground": {89}, "Psychic": {94},
                   "Grass": {22, 75}}
SP_ABIL0 = {1: "OVERGROW", 4: "BLAZE", 7: "TORRENT", 25: "STATIC", 129: "SWIFTSWIM", 92: "LEVITATE", 63: "SYNCHRONIZE"}
SP_ABIL1 = {74: "STURDY", 143: "THICKFAT", 19: "GUTS", 54: "CLOUDNINE", 95: "STURDY", 147: "MARVELSCALE"}
SP_ABILH = {1: "CHLOROPHYLL", 4: "SOLARPOWER", 7: "RAINDISH", 25: "LIGHTNINGROD", 129: "RATTLED"}
# species whose type gives a type id (internal ids of Gens 1-2 species, kept by every hack here)
TYPE_BY_SPECIES = [("Normal", 19, 0), ("Fire", 4, 0), ("Water", 7, 0), ("Grass", 1, 0), ("Poison", 1, 1),
                   ("Electric", 25, 0), ("Ice", 124, 0), ("Fighting", 66, 0), ("Ground", 50, 0), ("Flying", 16, 1),
                   ("Psychic", 63, 0), ("Bug", 10, 0), ("Rock", 74, 0), ("Ghost", 92, 0), ("Dragon", 147, 0),
                   ("Dark", 197, 0), ("Steel", 208, 0), ("Fairy", 35, 0)]


class Rom:
    """One hack ROM; `names` = {"species"|"moves"|"items"|"abilities": {id: name}} from the caller's reader or found
    here (FireRed family); `types` = {type id: name} or None (then found from species)."""

    def __init__(self, key, path, names=None, types=None, sp_table=None, h_slot=True, mv_table=None, evo=None,
                 ab_fields=None):
        self.key = key
        self.mv_given, self.evo_given, self.ab_given = mv_table, evo, ab_fields
        self.ref = None           # {"moves": {id: {power, acc, type, cat, prio}}, "species": {id: {...}}} (a hack's config)
        self.chart = None         # {(atk type id, def type id): multiplier x10} when the hack's own chart was read
        self.evo_limit = None     # species ids at or past this have no evolution data (the hack's table ends there)
        self.rom = open(path, "rb").read()
        self.R = word_counts(self.rom)
        self.how = {}
        self.names = names or {}
        if sp_table:
            self.sp_base, self.sp_stride = sp_table[0], sp_table[1]
            self.how["species_table"] = sp_table[2]
        else:
            r = species_table(self.rom, self.R)
            if r is None:
                raise RuntimeError("%s: species table not found" % key)
            self.sp_base, self.sp_stride, self.how["species_table"] = r
        for kind, (a, b, n, smax) in (("species", ("Bulbasaur", "Ivysaur", 3000, 400)),
                                      ("moves", ("Pound", "Karate Chop", 1000, 400)),
                                      ("abilities", ("Stench", "Drizzle", 600, 400)),
                                      ("items", ("Master Ball", "Ultra Ball", 1000, 400))):
            if kind not in self.names:
                d, how = names_inline(self.rom, self.R, a, b, n, smax=smax)
                if not d:
                    raise RuntimeError("%s: %s names not found" % (key, kind))
                self.names[kind] = d
                self.how[kind + "_names"] = how
        self.h_slot = h_slot
        self.types = types or self._types_from_species()
        self.tid = {v: k for k, v in self.types.items()}

    # ------------------------------------------------ species
    def sp_rec(self, i):
        o = self.sp_base + self.sp_stride * i
        return self.rom[o:o + self.sp_stride]

    def stats(self, i):
        return list(self.sp_rec(i)[:6])

    def sp_types(self, i):
        r = self.sp_rec(i)
        return r[6], r[7]

    def _types_from_species(self):
        out = {}
        for name, sp, k in TYPE_BY_SPECIES:
            t = self.sp_types(sp)[k]
            if name == "Fairy" and t == self.sp_types(19)[0]:
                continue                                  # Clefairy still Normal: no Fairy type in this hack
            out.setdefault(t, name)
        self.how["types"] = "type ids from the hack's own species types (%s)" % ", ".join(
            "%s=%d" % (n, t) for t, n in sorted(out.items()))
        return out

    def species_count(self):
        n = max(i for i, v in self.names["species"].items() if v and i < 5000) + 1
        while n > 1 and (self.sp_base + self.sp_stride * n > len(self.rom)):
            n -= 1
        return n

    def ability_fields(self):
        if self.ab_given:
            self.how["ability_fields"] = self.ab_given[1]
            return self.ab_given[0]
        ab = {norm(v): k for k, v in sorted(self.names["abilities"].items(), reverse=True) if v and "{" not in v}
        recs = {i: int.from_bytes(self.sp_rec(i), "little") for i in set(SP_ABIL0) | set(SP_ABIL1) | set(SP_ABILH)}
        nb = self.sp_stride * 8
        out = {}
        SL = (("0", SP_ABIL0), ("1", SP_ABIL1), ("H", SP_ABILH))
        if self.ref:
            rs = self.ref["species"]
            SL = tuple((k, {i: norm(rs[i]["abilities"][j]) for i in sorted(rs)[:80] if len(rs[i]["abilities"]) > j})
                       for j, k in enumerate(("0", "1", "H")))
            recs = {i: int.from_bytes(self.sp_rec(i), "little") for i in sorted(rs)[:80]}
        for slot, t in SL:
            tests = {i: ab[n] for i, n in t.items() if n in ab and any(self.stats(i))}
            f = None
            for w in (16, 8):
                g = find_field(recs, tests, (w,), nb, need=0.6)
                if g and g[0] % 8 == 0 and (f is None or g[2] > f[2]):
                    f = g
            if f and slot == "H" and any(out.get(k) and f[0] == out[k][0] for k in ("0", "1")):
                taken = {out[k][0] for k in ("0", "1") if out.get(k)}
                f = None
                for w in (16, 8):
                    for b in range(0, nb - w + 1, 8):
                        if b in taken:
                            continue
                        g = find_field(recs, tests, (w,), b + w, need=0.6)
                        if g and g[0] == b and (f is None or g[2] > f[2]):
                            f = g
            if f:
                out[slot] = f
        self.how["ability_fields"] = ", ".join("slot %s at +%d (%d bits, %.0f%% of known species)" % (
            k, v[0] // 8, v[1], 100 * v[2]) for k, v in out.items())
        return out

    def evolutions(self):
        """{species: [targets]} from the hack's own evolution data, or None."""
        rom = self.rom
        n = self.species_count()
        if self.evo_given:
            base, E, how = self.evo_given
            out = {}
            for i in range(n):
                lst = []
                for k in range(E // 8):
                    o = base + E * i + 8 * k
                    mt, prm, tg = struct.unpack_from("<HHH", rom, o)
                    if mt and mt != 0xFFFF and 0 < tg < n:
                        lst.append(tg)
                out[i] = lst
            self.how["evolutions"] = how
            return out
        # anchors present in this hack (stats not zeroed): (species, level param, target)
        anchors = [(1, 16, 2), (2, 32, 3), (4, 16, 5), (10, 7, 11), (16, 18, 17), (129, 20, 130), (147, 30, 148),
                   (74, 25, 75), (63, 16, 64), (7, 16, 8), (41, 22, 42), (60, 25, 61), (92, 25, 93)]
        if self.ref:
            anchors = [(i, lv, tg) for i, d in sorted(self.ref["species"].items())[:120] for (lv, tg) in d["evo"][:1]
                       if lv][:16]
        anchors = [a for a in anchors if any(self.stats(a[0])) and any(self.stats(a[2]))]
        need = max(2, int(0.6 * len(anchors) + 0.5))
        # array form: struct Evolution {u16 method, param, target, pad} x EVOS_PER_MON per species
        best = None
        if anchors:
            s0, p0, t0 = anchors[0]
            pat = struct.pack("<HH", p0, t0)
            q = rom.find(pat)
            while q >= 0 and best is None:
                p = q - 2
                if p % 2 == 0:
                    for E in range(8, 8 * 33, 8):
                        base = p - E * s0
                        if base < 0:
                            continue
                        hit = sum(1 for (sa, pa, ta) in anchors
                                  if base + E * sa + 6 <= len(rom) and struct.unpack_from("<HH", rom, base + E * sa + 2) == (pa, ta))
                        if hit >= need:
                            best = (base, E, hit)
                            break
                q = rom.find(pat, q + 1)
        if best:
            base, E, hit = best
            out = {}
            for i in range(n):
                lst = []
                for k in range(E // 8):
                    o = base + E * i + 8 * k
                    if o + 8 > len(rom):
                        break
                    mt, prm, tg = struct.unpack_from("<HHH", rom, o)
                    if mt == 0 or mt == 0xFFFF:
                        continue
                    if 0 < tg < n:
                        lst.append(tg)
                out[i] = lst
            self.how["evolutions"] = "evolution array 0x%08X, %d entries of 8 bytes per species (%d of %d known level " \
                                     "evolutions match)" % (GBA + base, E // 8, hit, len(anchors))
            return out
        # pointer-array form (Elite Redux): const struct Evolution *const gEvolutionTable[species]
        for (s0, p0, t0) in anchors[:3]:
            q = rom.find(struct.pack("<HH", p0, t0))
            while q >= 0:
                w = struct.pack("<I", GBA + q - 2)
                x = rom.find(w)
                while x >= 0:
                    if x % 4 == 0:
                        base = x - 4 * s0
                        hit = 0
                        for (sa, pa, ta) in anchors:
                            v = struct.unpack_from("<I", rom, base + 4 * sa)[0] if base + 4 * sa + 4 <= len(rom) else 0
                            if GBA <= v < GBA + len(rom) - 8 and struct.unpack_from("<HH", rom, v - GBA + 2) == (pa, ta):
                                hit += 1
                        if hit >= need:
                            es = 8
                            out = {}
                            for i in range(n):
                                v = struct.unpack_from("<I", rom, base + 4 * i)[0]
                                lst = []
                                if GBA <= v < GBA + len(rom) - 16 * es:
                                    for k in range(EVOS_MAX):
                                        mt, prm, tg = struct.unpack_from("<HHH", rom, v - GBA + es * k)
                                        if mt in (0, 0xFFFF) and (mt == 0xFFFF or (prm == 0 and tg == 0)):
                                            break
                                        if 0 < tg < n:
                                            lst.append(tg)
                                out[i] = lst
                            self.how["evolutions"] = "evolution list pointers per species at 0x%08X (gEvolutionTable form), " \
                                                     "8-byte entries (%d of %d known level evolutions match)" % (GBA + base, hit, len(anchors))
                            return out
                    x = rom.find(w, x + 1)
                q = rom.find(struct.pack("<HH", p0, t0), q + 1)
        # pointer form: a field of the species record points at {method, param, target, ...} lists
        for off in range(0, self.sp_stride - 3, 4):
            for es in (8, 12, 16):
                hit = 0
                for (sa, pa, ta) in anchors:
                    q = struct.unpack_from("<I", self.sp_rec(sa), off)[0]
                    if GBA <= q < GBA + len(rom) - 8 and struct.unpack_from("<HH", rom, q - GBA + 2) == (pa, ta):
                        hit += 1
                if hit < need:
                    continue
                q1 = struct.unpack_from("<I", self.sp_rec(anchors[0][0]), off)[0] - GBA
                term = struct.unpack_from("<H", rom, q1 + es)[0]
                out = {}
                for i in range(n):
                    q = struct.unpack_from("<I", self.sp_rec(i), off)[0]
                    lst = []
                    if GBA <= q < GBA + len(rom) - 16 * es:
                        o = q - GBA
                        for k in range(16):
                            mt, prm, tg = struct.unpack_from("<HHH", rom, o + es * k)
                            if mt == term or (mt == 0 and prm == 0 and tg == 0) or mt == 0xFFFF:
                                break
                            if 0 < tg < n:
                                lst.append(tg)
                    out[i] = lst
                self.how["evolutions"] = "evolution lists by pointer at +%d of the species record, %d-byte entries, " \
                                         "end method 0x%04X (%d of %d known level evolutions match)" % (
                                             off, es, term, hit, len(anchors))
                return out
        return None

    # ------------------------------------------------ moves
    def move_table(self):
        """(fields, window(i) -> int, how) from candidate tables (power-byte runs and name-pointer tables)."""
        rom = self.rom
        cands = []
        if self.mv_given and len(self.mv_given) > 3:
            return self._move_layout(*self.mv_given)
        if self.mv_given:
            cands.append(self.mv_given)
        pw = [40, 50, 15, 18, 80, 40]
        a = np.frombuffer(rom, dtype=np.uint8)
        base0 = np.nonzero(a == pw[0])[0]
        for s in range(8, 96):
            c = base0[base0 + 7 * s < len(a)]
            for k, p in ((1, 50), (2, 15), (4, 80), (5, 40), (6, 75), (7, 75)):   # Comet Punch (3) differs in some hacks
                c = c[a[c + k * s] == p]
            for m in c.tolist():
                cands.append((m, s, "power-byte run"))
        # name pointers: the record holds a pointer to the move's name
        mv = self.names["moves"]
        for a, b in (("Pound", "Karate Chop"), ("POUND", "KARATE CHOP")):
            p = rom.find(g3text.enc(a))
            while p >= 0:
                w = struct.pack("<I", GBA + p)
                q = rom.find(w)
                while q >= 0:
                    if q % 4 == 0:
                        for s in range(8, 128, 4):
                            v = struct.unpack_from("<I", rom, q + s)[0]
                            if GBA <= v < GBA + len(rom) and norm(g3text.dec(rom, v - GBA, 20)) == norm(b):
                                cands.append((q, s, "name-pointer table"))
                                break
                    q = rom.find(w, q + 1)
                p = rom.find(g3text.enc(a), p + 1)
        del mv
        P_, A_, Q_, C_, T_ = MV_POWER, MV_ACC, MV_PRIO, MV_CAT_CLASSES, MV_TYPE_CLASSES
        if self.ref:
            rm = self.ref["moves"]
            ids_ = [i for i in sorted(rm) if i < 400][:120]
            P_ = {i: rm[i]["power"] for i in ids_}
            A_ = {i: rm[i]["acc"] for i in ids_ if 0 < rm[i]["acc"] <= 100}
            Q_ = {i: rm[i]["prio"] for i in ids_}
            C_ = [{i for i in ids_ if rm[i]["cat"] == c} for c in ("Physical", "Special", "Status")]
            T_ = {}
            for i in ids_:
                T_.setdefault(rm[i]["type"], set()).add(i)
            pw8 = [P_.get(i) for i in range(1, 9)]
            a = np.frombuffer(rom, dtype=np.uint8)
            for s in range(8, 96):
                c = np.nonzero(a == pw8[0])[0]
                c = c[c + 7 * s < len(a)]
                for k in range(1, 8):
                    c = c[a[c + k * s] == pw8[k]]
                for m in c.tolist():
                    cands.insert(0, (m, s, "power-byte run (the hack's own config powers, moves 1-8)"))
        tests_ids = set(P_) | set(A_) | set(Q_) | set().union(*C_) | set().union(*T_.values())
        tval = {n: t for t, n in self.types.items()}
        best = None
        for pos, s, kind in cands if not self.mv_given else cands[:1]:
            for k in range(0, s, 1 if kind == "power-byte run" else 4):
                start = pos - k
                if start - s < 0:
                    continue
                recs = {}
                for i in tests_ids:
                    o = start + s * (i - 1)
                    if 0 <= o and o + s <= len(rom):
                        recs[i] = int.from_bytes(rom[o:o + s], "little")
                nb = 8 * s
                fp = find_field(recs, P_, (8, 9, 10), nb, need=0.85)
                if not fp:
                    continue
                cls = list(T_.values())
                vals = {ci: tval.get(n) for ci, n in enumerate(T_)}
                ft = find_field(recs, None, (5, 8), nb, classes=cls, values=vals)
                if not ft:
                    continue
                fa = find_field(recs, A_, (7, 8), nb, need=0.85)
                if not fa:
                    continue
                score = fp[2] + fa[2] + (1 if self.R.get(GBA + start - s, 0) else 0)
                if best is None or score > best[0]:
                    best = (score, start, s, kind, fp, ft, fa, recs)
            if best and best[0] >= 3:
                break
        if not best:
            raise RuntimeError("%s: move table not found" % self.key)
        score, start, s, kind, fp, ft, fa, recs = best
        nb = 8 * s
        fc = find_field(recs, None, (2, 8), nb, classes=C_)
        fq = None
        for w in (8, 6, 5, 4, 3):
            g = find_field(recs, Q_, (w,), nb, signed=True, need=0.97 if self.ref else 1.0)
            if g:
                fq = g
                break
        catv = None
        if fc:
            catv = [max(set(v), key=v.count) for v in
                    ([bitfield(recs[i], fc[0], fc[1]) for i in cl if i in recs] for cl in C_)]
        self.mv_start, self.mv_stride = start, s
        self.mv_f = {"power": fp, "type": ft, "acc": fa, "cat": fc, "prio": fq, "catv": catv}
        self.how["moves_table"] = ("%s, move 1 window at 0x%08X stride %d; power bits %d+%d, type bits %d+%d, accuracy "
                                   "bits %d+%d, %s, %s" % (kind, GBA + start, s, fp[0], fp[1], ft[0], ft[1], fa[0], fa[1],
                                   "split bits %d+%d (physical %d, special %d, status %d)" % (fc[0], fc[1], *catv) if fc
                                   else "no physical/special split field (category by type, as Gen 3)",
                                   "priority bits %d+%d" % (fq[0], fq[1]) if fq else "priority field not found (0)"))
        return self.mv_f

    def _move_layout(self, start, s, kind, layout):
        """a known record layout (pokefirered BattleMove); the split byte counts only when the hack fills it
        (status moves 2, damaging moves 0/1). The literal can point a few bytes off the record start (a hack's own
        code may load &gBattleMoves[0].field): the start with the most plausible records wins."""
        rom = self.rom
        n = max(self.names["moves"]) + 1

        def plaus(st0):
            g = 0
            for i in range(1, n):
                o = st0 + s * (i - 1)
                if o < 0 or o + s > len(rom):
                    return -1
                pw, ty, ac, sp = rom[o + layout["power"]], rom[o + layout["type"]], rom[o + layout["acc"]], rom[o + layout["split"]]
                g += (ac <= 101) + (ty in self.types) + (pw <= 250) + ((pw == 0) == (sp == 2))
            return g
        start = max((start + d for d in range(-4, 5)), key=lambda x: (plaus(x), -abs(x - start)))
        f = {k: (8 * o, 8, 1.0) for k, o in layout.items() if k != "split"}
        f["prio"] = (8 * layout["prio"], 8, 1.0)
        n = max(self.names["moves"]) + 1
        st = dm = good_st = good_dm = ones = 0
        for i in range(1, n):
            o = start + s * (i - 1)
            pw, sp = rom[o + layout["power"]], rom[o + layout["split"]]
            nm = self.names["moves"].get(i) or ""
            if not re.search(r"[A-Za-z]{3}", nm) or rom[o + layout["acc"]] > 101 or rom[o + layout["type"]] not in self.types:
                continue
            if pw == 0:
                st += 1
                good_st += sp == 2
            else:
                dm += 1
                good_dm += sp in (0, 1)
                ones += sp == 1
        split = st and dm and good_st / st > 0.9 and good_dm / dm > 0.95 and ones > 10
        f["cat"] = (8 * layout["split"], 8, 1.0) if split else None
        f["catv"] = [0, 1, 2] if split else None
        self.mv_start, self.mv_stride, self.mv_f = start, s, f
        self.how["moves_table"] = "%s, move 1 at 0x%08X stride %d, pokefirered layout (power +%d, type +%d, accuracy +%d, " \
            "priority +%d); %s" % (kind, GBA + start, s, layout["power"], layout["type"], layout["acc"], layout["prio"],
                                   "split byte +%d filled by the hack (status %.0f%% = 2, damaging %.0f%% in 0/1)" % (
                                       layout["split"], 100 * good_st / st, 100 * good_dm / dm) if split else
                                   "no split byte (category by type, as Gen 3)")
        return f

    def move(self, i):
        o = self.mv_start + self.mv_stride * (i - 1)
        if o < 0 or o + self.mv_stride > len(self.rom):
            return None
        x = int.from_bytes(self.rom[o:o + self.mv_stride], "little")
        f = self.mv_f
        d = {"power": bitfield(x, *f["power"][:2]), "type": bitfield(x, *f["type"][:2]),
             "acc": bitfield(x, *f["acc"][:2]), "prio": bitfield(x, *f["prio"][:2], signed=True) if f["prio"] else 0}
        if f["cat"]:
            c = bitfield(x, *f["cat"][:2])
            d["cat"] = {f["catv"][0]: "Physical", f["catv"][1]: "Special", f["catv"][2]: "Status"}.get(c)
        else:
            d["cat"] = None
        return d


# ------------------------------------------------------------------ FireRed family: tables through the retail literals
def fr_rom(key, path):
    """The FireRed-based hacks keep pokefirered's code: every table is found as the hack's value of the retail literal
    in the retail functions that load it (lane H2's h2lib, masked signatures), with pokefirered's record layouts."""
    sys.path.insert(0, os.path.join(LIVE, "fr", "tools"))
    import h2lib as L
    from collections import Counter
    rom = open(path, "rb").read()
    clean, funcs, syms = L.retail()

    def lit(sym):
        c = Counter()
        for n in [n for n in funcs if syms[sym] in L.retail_lits(n)]:
            v = L.hack_lit(rom, n, syms[sym])
            if v:
                c[v] += 1
        if not c:
            return None, None
        v, k = c.most_common(1)[0]
        return v - GBA, "the hack's %s (0x%08X, the literal of %d retail functions)" % (sym, v, k)

    def lits_all(sym):
        c = Counter()
        for n in [n for n in funcs if syms[sym] in L.retail_lits(n)]:
            v = L.hack_lit(rom, n, syms[sym])
            if v:
                c[v] += 1
        return c

    R = word_counts(rom)
    FALLBACK = {"gSpeciesNames": ("Bulbasaur", "Ivysaur"), "gMoveNames": ("Pound", "Karate Chop"),
                "gAbilityNames": ("Stench", "Drizzle"), "gItems": ("Master Ball", "Ultra Ball")}

    def table(sym, stride, count, field=0):
        b, how = lit(sym)
        if b is None:
            d, how = names_inline(rom, R, *FALLBACK[sym], count)
            if not d:
                raise RuntimeError("%s: %s not found" % (key, sym))
            return d, "no retail literal left for %s; %s" % (sym, how)
        return {i: g3text.dec(rom, b + stride * i + field, min(stride, 20)) for i in range(count)
                if b + stride * i + stride <= len(rom)}, how + " stride %d" % stride

    names, how = {}, {}


    for kind, sym, st, cnt in (("species", "gSpeciesNames", 11, 2500), ("moves", "gMoveNames", 13, 1000),
                               ("abilities", "gAbilityNames", 13, 400), ("items", "gItems", 44, 1000)):
        d, hw = table(sym, st, cnt)
        # stop at the first run of 8 undecodable names (end of the hack's table)
        out, bad = {}, 0
        for i in range(cnt):
            v = d.get(i, "")
            if not v or "{" in v:
                bad += 1
                if bad >= 8 and i > 300:
                    break
                continue
            bad = 0
            out[i] = v
        names[kind] = out
        how[kind + "_names"] = hw
    tb, th = lit("gTypeNames")
    types = {}
    for i in range(32):
        nm = g3text.dec(rom, tb + 7 * i, 7)
        if not nm or "{" in nm:
            break
        if nm.strip() and nm.upper().strip() not in ("???", "?????"):
            types[i] = {"FIGHT": "Fighting", "ELECTR": "Electric", "PSYCHC": "Psychic"}.get(nm.upper(), nm.capitalize())
    sp, sph = lit("gSpeciesInfo")
    mv, mvh = lit("gBattleMoves")
    nsp = max(names["species"]) + 1
    best = None
    evc = lits_all("gEvolutionTable")

    def valid(ev, E, i):
        bad = good = 0
        for k in range(E // 8):
            o = ev + E * i + 8 * k
            if o + 8 > len(rom):
                return False
            mt, prm, tg, pad = struct.unpack_from("<HHHH", rom, o)
            if mt == 0 and prm == 0 and tg == 0:
                continue
            if 0 < mt < 0x100 and 0 < tg < nsp:
                good += 1
            else:
                bad += 1
        return bad == 0

    for ev in [v - GBA for v in evc]:
        for E in range(40, 8 * 33, 8):
            sc = sum(valid(ev, E, i) for i in range(1, min(nsp, 412))) / (min(nsp, 412) - 1)
            if best is None or sc > best[1] + 0.02:
                best = (E, sc, ev)
    evo_limit = None
    if best and best[1] > 0.95:
        E, _, ev = best
        for i in range(1, nsp):
            if not valid(ev, E, i) and i >= 412:
                evo_limit = i
                break
    # the hack's own type chart: pokefirered's gTypeEffectiveness triplets (atk, def, x10), 0xFE separator, 0xFF end
    chart, chart_how = None, None
    cb, cbh = lit("gTypeEffectiveness")
    if cb is not None:
        c, o = {}, cb
        while o + 3 <= len(rom) and rom[o] != 0xFF and len(c) < 600:
            if rom[o] == 0xFE:
                o += 3
                continue
            a, d, m = rom[o:o + 3]
            if m not in (0, 5, 10, 20):
                c = None
                break
            c[(a, d)] = m
            o += 3
        if c:
            chart, chart_how = c, cbh + ": %d entries" % len(c)
    r = Rom(key, path, names=names, types=types, sp_table=(sp, 28, sph + ", 28-byte BaseStats"),
            mv_table=(mv + 12, 12, "gBattleMoves", {"power": 1, "type": 2, "acc": 3, "prio": 7, "split": 10}),
            evo=(best[2], best[0], "the hack's gEvolutionTable (0x%08X, a literal of %d retail functions), %d entries "
                 "of 8 bytes per species (%.0f%% of the first 411 species valid%s)" % (
                     GBA + best[2], evc[GBA + best[2]], best[0] // 8, 100 * best[1],
                     "; the table ends at species %d, later ids are not species" % evo_limit if evo_limit else ""))
            if best and best[1] > 0.95 else None,
            ab_fields=({"0": (22 * 8, 8, 1.0), "1": (23 * 8, 8, 1.0)}, "pokefirered BaseStats abilities[2] at +22/+23 "
                       "(the hidden ability of CFRU hacks is not an ABILITY_NUM slot)"), h_slot=False)
    r.how.update(how)
    r.evo_limit = evo_limit
    if chart:
        r.chart = chart
        r.how["chart"] = chart_how
    r.how["types"] = "the hack's gTypeNames (0x%08X): %s" % (GBA + tb, ", ".join("%d %s" % kv for kv in types.items()))
    return r


# ------------------------------------------------------------------ Emerald family: the lanes' readers for names/ids
def _inv(d):
    out = {}
    for k, v in d.items():
        if isinstance(v, int) and v > 0:
            out.setdefault(v, k)
    return out


def _chart_any(r):
    """the hack's own chart: pokeemerald triplets (gTypeEffectiveness) or the expansion's u16 matrix (Q4.12)."""
    rom = r.rom
    t = r.tid
    nrm, fire, water, rock, ghost, steel = (t.get(x) for x in ("Normal", "Fire", "Water", "Rock", "Ghost", "Steel"))
    # triplets: Normal vs Rock x0.5, Normal vs Steel x0.5 at the head of the retail list
    pat = bytes([nrm, rock, 5, nrm, steel, 5])
    p = rom.find(pat)
    while p >= 0:
        c, o, okk = {}, p, True
        while o + 3 <= len(rom) and rom[o] != 0xFF and len(c) < 700:
            if rom[o] == 0xFE:
                o += 3
                continue
            a, d, m = rom[o:o + 3]
            if m not in (0, 5, 10, 20) or a not in r.types or d not in r.types:
                okk = False
                break
            c[(a, d)] = m
            o += 3
        if okk and len(c) > 80 and r.R.get(GBA + p, 0):
            r.chart = c
            r.how["chart"] = "the hack's type chart triplets at 0x%08X (%d entries, referenced)" % (GBA + p, len(c))
            return
        p = rom.find(pat, p + 1)
    # matrix: row Normal = 1,1,1,1,1,0.5,1,0,0.5 ... (Q4.12 u16), n = number of type ids
    n = max(r.types) + 1
    row = {nrm: 0x1000, rock: 0x0800, ghost: 0x0000, steel: 0x0800}
    for es, fmt in ((2, "H"), (4, "I")):
        for nn in range(n, n + 4):
            pat = b"".join(struct.pack("<" + fmt, row.get(j, 0x1000)) for j in range(min(nn, 10)))
            p = rom.find(pat)
            while p >= 0:
                base = p - es * nn * nrm
                if base >= 0:
                    vals = struct.unpack_from("<%d%s" % (nn * nn, fmt), rom, base)
                    if set(vals) <= {0, 0x800, 0x1000, 0x2000} and vals[nn * fire + water] == 0x800 and \
                            vals[nn * water + fire] == 0x2000:
                        r.chart = {(a, d): {0: 0, 0x800: 5, 0x1000: 10, 0x2000: 20}[vals[nn * a + d]]
                                   for a in r.types if a < nn for d in r.types if d < nn}
                        r.how["chart"] = "the hack's type matrix (Q4.12, %d-byte cells) at 0x%08X, %d x %d" % (
                            es, GBA + base, nn, nn)
                        return
                p = rom.find(pat, p + 1)


def em_rom(key):
    """lane X2/K2 hacks: names/ids by x2gen.Ids (the hack's own name tables, else its reference constants), species
    table by hackdata; moves, abilities, evolutions and chart found here by signature."""
    sys.path.insert(0, os.path.join(LIVE, "em", "tools"))
    import hackdata as HD
    import x2gen
    hd = HD.HackData(key)
    ids = x2gen.Ids(hd)
    names = {"species": _inv(ids.sp), "moves": _inv(ids.mv), "items": _inv(ids.it), "abilities": _inv(ids.ab)}
    r = Rom(key, hd.h["plain"], names=names, types={k: v for k, v in hd.type_names().items()},
            sp_table=(hd.sp_base, hd.sp_stride, "lane H3/X2 hackdata: " + hd.sp_how), h_slot=True)
    r.how.update({k + "_names": v for k, v in ids.source.items()})
    if key == "inclement":
        # Inclement changes the known species (stats, abilities), so the reference's own layout and refsym anchors:
        # rhh-legacy-2021-08 BaseStats abilities[3] u16 at +0x16, gEvolutionTable refsym 0x083C45E8 (EVOS_PER_MON 10)
        r.ab_given = ({"0": (0x16 * 8, 16, 1.0), "1": (0x18 * 8, 16, 1.0), "H": (0x1A * 8, 16, 1.0)},
                      "rhh-legacy-2021-08 struct BaseStats abilities[3] (u16) at +0x16 (Inclement changes the known species)")
        ev = hd.sym("gEvolutionTable")
        r.evo_given = (ev - GBA, 80, "refsym gEvolutionTable 0x%08X (anchor), rhh-legacy-2021-08 EVOS_PER_MON 10" % ev)
    _chart_any(r)
    return r


def x3_rom(key):
    """lane X3/K1 hacks: names/ids and the species table by x3data.XData."""
    sys.path.insert(0, os.path.join(LIVE, "x3", "tools"))
    import x3data as XD
    x = XD.XData(key)
    names = {"species": _inv(x.sp), "moves": _inv(x.mv), "items": _inv(x.it), "abilities": _inv(x.ab)}
    r = Rom(key, x.h["plain"], names=names, types=dict(x.types), sp_table=(x.sp_base, x.sp_stride, x.sp_how), h_slot=True)
    if key == "elite-redux":
        r.ref = er_config(names)
        r.how["signature"] = "Elite Redux rebalances moves and species: the known values the tables are found by come " \
                             "from er-config @3073176 (the config the hack's source pins), not from retail"
    r.how.update({k + "_names": v for k, v in x.src.items()})
    _chart_any(r)
    return r


# ------------------------------------------------------------------ Elite Redux: its published config as the signature
def er_config(names):
    """{"moves": {id: {power, acc, type, cat, prio}}, "species": {id: {abilities, evo}}} from er-config (the commit the
    hack's source pins); ids by the hack's own enums (x3data). Used only to recognise the ROM's own tables."""
    d = "/home/gyarados/AI/is2l-cloud/thirdparty/er-config"
    inv = {k: {norm(v): i for i, v in names[k].items()} for k in names}
    moves = {}
    for blk in open(os.path.join(d, "MoveList.textproto")).read().split("\nmoves {")[1:]:
        m = re.search(r"\bid: MOVE_(\w+)", blk)
        if not m or norm(m.group(1)) not in inv["moves"]:
            continue
        g = lambda k, dflt=0: int(re.search(r"\n  %s: (-?\d+)" % k, blk).group(1)) if re.search(r"\n  %s: (-?\d+)" % k, blk) else dflt
        sp = re.search(r"\n  split: (\w+)", blk)
        ty = re.search(r"\n  type: TYPE_(\w+)", blk)
        moves[inv["moves"][norm(m.group(1))]] = {
            "power": g("power"), "acc": g("accuracy"), "prio": g("priority"), "type": ty.group(1).capitalize() if ty else "Normal",
            "cat": {"PHYSICAL": "Physical", "SPECIAL": "Special"}.get(sp.group(1) if sp else "", "Status")}
    species = {}
    for blk in open(os.path.join(d, "SpeciesList.textproto")).read().split("\nspecies {")[1:]:
        m = re.search(r"\bid: SPECIES_(\w+)", blk)
        if not m or norm(m.group(1)) not in inv["species"]:
            continue
        ab = [norm(x) for x in re.findall(r"\n  ability: ABILITY_(\w+)", blk)]
        evo = []
        for e in re.findall(r"\n  evo \{(.*?)\n  \}", blk, re.S):
            t = re.search(r"to: SPECIES_(\w+)", e)
            lv = re.search(r"level: (\d+)", e)
            if t and norm(t.group(1)) in inv["species"]:
                evo.append((int(lv.group(1)) if lv else 0, inv["species"][norm(t.group(1))]))
        species[inv["species"][norm(m.group(1))]] = {"abilities": ab, "evo": evo}
    return {"moves": moves, "species": species}
