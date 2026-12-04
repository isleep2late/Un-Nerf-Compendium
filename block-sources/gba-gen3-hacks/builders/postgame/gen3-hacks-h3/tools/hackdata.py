"""UNTESTED DRAFT. Lane H3: read an Emerald-based hack's own data (trainers, classes, species types, scripts) and its
reference source's id constants. Everything is read from the plain hack ROM (read only) and from the reference trees
the hack-unnerf refsym pass built (read only)."""
import gzip
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-r8b/tools")
import g3text  # noqa: E402
import hacklist  # noqa: E402

GBA = 0x08000000
REFTREE = "/home/gyarados/AI/Games/is2l/bundle-2026-10-12/scratch/hu-ref"
# reference source tree per hack (the refsym pass's best reference for that hack)
REF = {"inclement": "rhh-legacy-2021-08", "scorched-silver": "expansion-1.6.2", "super-mariomon": "expansion-1.6.2",
       "tre-johto": "expansion-1.6.2", "elite-redux": "elite-redux", "heart-and-soul": "heart-and-soul-2.0.6",
       "lazarus": "expansion-1.9.4", "seaglass": "expansion-1.9.2", "soulgold-gba": "expansion-1.15.2"}
# engine group: "legacy" = agbcc pokeemerald-style code (FacilityMon 16 bytes, CreateMonWithNature, 8-arg CreateMon)
ENGINE = {"inclement": "legacy", "scorched-silver": "legacy", "super-mariomon": "legacy", "tre-johto": "legacy",
          "elite-redux": "er", "heart-and-soul": "e115", "lazarus": "e19", "seaglass": "e19", "soulgold-gba": "e115"}
EMERALD_KEYS = [h["key"] for h in hacklist.HACKS if h["base"] == "em"]


def norm(s):
    return re.sub(r"[^A-Z0-9]", "", s.upper())


# ------------------------------------------------------------------ constants from the reference source
def _defines(path, prefix):
    out = {}
    if not os.path.exists(path):
        return out
    txt = open(path, errors="replace").read()
    for extra in ("opponents.h", "global.h", "trainers.h", "flags.h", "vars.h"):
        ep = os.path.join(os.path.dirname(path), extra)
        if os.path.exists(ep) and ep != path:
            txt = open(ep, errors="replace").read() + "\n" + txt
    raw = {}
    for m in re.finditer(r"^#define\s+([A-Za-z_]\w*)\s+(.+?)\s*(?://.*)?$", txt, re.M):
        raw[m.group(1)] = m.group(2).strip()
    for m in re.finditer(r"^\s*(%s\w+)\s*(?:=\s*([^,\n]+))?,\s*(?://.*)?$" % prefix, txt, re.M):
        pass  # enums handled by _enums

    def ev(name, depth=0):
        if name in out:
            return out[name]
        if depth > 30 or name not in raw:
            return None
        e = raw[name]
        e = re.sub(r"/\*.*?\*/", "", e)
        toks = re.sub(r"\b([A-Z_][A-Z0-9_]*)\b", lambda m: str(ev(m.group(1), depth + 1)) if m.group(1) in raw else m.group(1), e)
        try:
            v = int(eval(toks, {"__builtins__": {}}, {}))
        except Exception:
            return None
        out[name] = v
        return v
    for k in raw:
        if k.startswith(prefix):
            ev(k)
    return {k: v for k, v in out.items() if k.startswith(prefix)}


def _enums(path, prefix):
    """C enums: NAME[ = expr], sequential."""
    out = {}
    if not os.path.exists(path):
        return out
    txt = open(path, errors="replace").read()
    txt = re.sub(r"/\*.*?\*/", "", txt, flags=re.S)
    txt = re.sub(r"//[^\n]*", "", txt)
    for body in re.findall(r"\benum\b[^{;]*\{(.*?)\}", txt, re.S):
        cur = -1
        known = {}
        for ent in body.split(","):
            ent = ent.strip()
            if not ent or ent.startswith("#"):
                continue
            ent = re.sub(r"^#.*$", "", ent, flags=re.M).strip()
            m = re.match(r"^([A-Za-z_]\w*)\s*(?:=\s*(.+))?$", ent, re.S)
            if not m:
                continue
            name, expr = m.group(1), m.group(2)
            if expr:
                e = re.sub(r"\b([A-Za-z_]\w*)\b", lambda mm: str(known.get(mm.group(1), out.get(mm.group(1), mm.group(1)))), expr)
                try:
                    cur = int(eval(e, {"__builtins__": {}}, {}))
                except Exception:
                    cur = cur + 1
            else:
                cur += 1
            known[name] = cur
            if name.startswith(prefix):
                out[name] = cur
    return out


def consts(ref):
    d = os.path.join(REFTREE, ref, "include", "constants")
    c = {}
    for f, p in (("species", "SPECIES_"), ("moves", "MOVE_"), ("items", "ITEM_"), ("abilities", "ABILITY_"),
                 ("pokemon", "TYPE_"), ("trainers", "TRAINER_CLASS_"), ("flags", "FLAG_"), ("vars", "VAR_")):
        path = os.path.join(d, f + ".h")
        v = _enums(path, p)
        v.update(_defines(path, p))
        c[f] = v
    return c


# ------------------------------------------------------------------ the hack
class HackData:
    def __init__(self, key):
        self.h = hacklist.BYKEY[key]
        self.key = key
        self.rom = open(self.h["plain"], "rb").read()
        self.ref = REF[key]
        self.engine = ENGINE[key]
        self.rs = json.load(gzip.open(self.h["refsym"]))["symbols"] if self.h["refsym"] else {}
        self.c = consts(self.ref)
        self._species_tab()

    def sym(self, name):
        s = self.rs.get(name)
        if s and s.get("addr") and s.get("conf") not in (None, "none", "ambiguous", "conflict"):
            return int(s["addr"], 16)
        return None

    def u16(self, o):
        return struct.unpack_from("<H", self.rom, o)[0]

    def u32(self, o):
        return struct.unpack_from("<I", self.rom, o)[0]

    # species base stats: found by Bulbasaur's and Ivysaur's base stats, so the stride is the hack's own
    # base stats of species with these national numbers (retail values); two of them at the same stride fix the table
    KNOWN = [(1, [45, 49, 49, 45, 65, 65]), (2, [60, 62, 63, 60, 80, 80]), (3, [80, 82, 83, 80, 100, 100]),
             (10, [45, 30, 35, 45, 20, 20]), (11, [50, 20, 55, 30, 25, 25]), (129, [20, 10, 55, 80, 15, 20]),
             (150, [106, 110, 90, 130, 154, 90]), (151, [100] * 6), (251, [100] * 6)]
    # Inclement's species data is its own (randomised stats); its table is the refsym gBaseStats, stride of its reference
    SPECIES_OVERRIDE = {"inclement": (0x3A97C4, 36)}

    def _species_tab(self):
        if self.key in self.SPECIES_OVERRIDE:
            self.sp_base, self.sp_stride = self.SPECIES_OVERRIDE[self.key]
            self.sp_how = "override (refsym gBaseStats, reference stride)"
            return
        votes = {}
        for x, (sa, va) in enumerate(self.KNOWN):
            for sb, vb in self.KNOWN[x + 1:]:
                st = 0
                while True:
                    i = self.rom.find(bytes(va), st)
                    if i < 0:
                        break
                    for s in range(24, 400, 4):
                        if self.rom[i + (sb - sa) * s:i + (sb - sa) * s + 6] == bytes(vb):
                            votes.setdefault((i - sa * s, s), set()).update((sa, sb))
                    st = i + 1
        if not votes:
            raise RuntimeError("%s: species table not found" % self.key)
        (base, stride), who = max(votes.items(), key=lambda kv: len(kv[1]))
        self.sp_base, self.sp_stride = base, stride
        self.sp_how = "base stats of national %s at stride %d" % (sorted(who), stride)

    def species_types(self, sp):
        o = self.sp_base + self.sp_stride * sp
        return self.rom[o + 6], self.rom[o + 7]

    def species_stats(self, sp):
        o = self.sp_base + self.sp_stride * sp
        return list(self.rom[o:o + 6])

    def type_names(self):
        out = {}
        for k, v in self.c["pokemon"].items():
            if k.startswith("TYPE_") and not k.startswith(("TYPE_NONE", "TYPE_MYSTERY")) and isinstance(v, int) and \
                    re.match(r"^TYPE_[A-Z]+$", k) and k not in ("TYPE_STELLAR",):
                out[v] = k[5:].capitalize()
        return out

    def ptr(self, v):
        return GBA <= v < GBA + len(self.rom)


# ------------------------------------------------------------------ name tables read from the hack itself
NAME_PAIRS = {"species": [("Bulbasaur", "Ivysaur"), ("BULBASAUR", "IVYSAUR")],
              "moves": [("Pound", "Karate Chop"), ("POUND", "KARATE CHOP")],
              "items": [("Master Ball", "Ultra Ball"), ("MASTER BALL", "ULTRA BALL"), ("Great Ball", "Ultra Ball"),
                        ("Ultra Ball", "Great Ball"), ("ULTRA BALL", "GREAT BALL")]}
NAME_FIRST = {"Bulbasaur": "SPECIES_BULBASAUR", "BULBASAUR": "SPECIES_BULBASAUR", "Pound": "MOVE_POUND", "POUND": "MOVE_POUND",
              "Master Ball": "ITEM_MASTER_BALL", "MASTER BALL": "ITEM_MASTER_BALL", "Great Ball": "ITEM_GREAT_BALL",
              "Ultra Ball": "ITEM_ULTRA_BALL", "ULTRA BALL": "ITEM_ULTRA_BALL"}


def rom_names(self, kind, count):
    """{normalised name: id} from the hack's own name table (entry 1 = the first name of the pair), or None."""
    for a, b in NAME_PAIRS[kind]:
        ea, eb = g3text.enc(a), g3text.enc(b)
        p = self.rom.find(ea)
        while p >= 0:
            q = self.rom.find(eb, p + 1, p + 400)
            first = self.c[{"species": "species", "moves": "moves", "items": "items"}[kind]].get(NAME_FIRST[a], 1)
            second = self.c[kind].get(NAME_FIRST.get(b, ""), first + 1)
            if q > 0 and second - first == 1:
                s = q - p
                base = p - s * first
                out = {}
                for i in range(1, count):
                    o = base + s * i
                    if o + 2 > len(self.rom):
                        break
                    nm = g3text.dec(self.rom, o, min(s, 20))
                    if not nm or "{" in nm:
                        continue
                    out.setdefault(norm(nm), i)
                if len(out) > 0.3 * count:
                    return out, "0x%08X stride %d" % (GBA + base, s)
            p = self.rom.find(ea, p + 1)
    return None, None


HackData.rom_names = rom_names
