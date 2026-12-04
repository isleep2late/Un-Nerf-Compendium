"""UNTESTED DRAFT (2026-12-02, lane X3). Data readers for Heart & Soul 2.0.6, SoulGold GBA 1.1.4 (both on
pokeemerald-expansion 1.15) and Elite Redux 2.65 beta 2 (its own engine).

Where each id comes from (every one is written to the generator output):
- Heart & Soul and SoulGold: species, move, item and ability ids are read from the hack's OWN tables in the ROM
  (gSpeciesInfo inline names, gMovesInfo / gItemsInfo name pointers, gAbilitiesInfo names), found by content; flag, var
  and type constants come from the source at the hack's engine version (Heart & Soul: its own public source at tag
  Release-v2.0.6; SoulGold: expansion/1.15.2, cloned to thirdparty/pokeemerald-expansion-1.15.2).
- Elite Redux: its public source (Elite-Redux/eliteredux-source 06da5759, the commit the hack-unnerf refbuild records
  for this ROM) keeps species/move/item/ability/trainer data in the er-config protos (submodule proto @ 3073176,
  cloned to thirdparty/er-config); the constants are built from SpeciesEnum/MoveEnum/ItemEnum/AbilityEnum/
  TrainerEnum.proto and the trainers from TrainerList.textproto. Flags and vars from the source tree's headers.
Struct layouts (sizeof/offsetof) were computed by compiling the hack's own preprocessed headers (Heart & Soul) and
read from the source (Elite Redux); SoulGold's 40-byte TrainerMon and 96-byte Pokemon were read from its own code."""
import gzip
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-h3/tools")
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-r8b/tools")
import g3text  # noqa: E402
import hacklist  # noqa: E402
import hackdata as HD  # noqa: E402
import scripts as S3  # noqa: E402
import s115  # noqa: E402

GBA = 0x08000000
ERCFG = "/home/gyarados/AI/is2l-cloud/thirdparty/er-config"
EXP115 = "/home/gyarados/AI/is2l-cloud/thirdparty/pokeemerald-expansion-1.15.2"
REFSYM = "/home/gyarados/AI/is2l-cloud/v104-draft/hack-unnerf/refsym"


def norm(s):
    return re.sub(r"[^A-Z0-9]", "", str(s).upper().replace("É", "E").replace("♀", "F").replace("♂", "M"))


# per hack: engine, constants tree, struct layouts, tables (addresses: refsym anchors or found by content here)
CFG = {
    "heart-and-soul": {"eng": "e115", "ref": "heart-and-soul-2.0.6", "refsym": "heart-and-soul-2.0.6",
                       "pk_size": 100, "lv_off": 84, "sp_base": 0x087E6544, "sp_stride": 268, "sp_name": 44,
                       "sp_count": 1574, "tr_base": 0x084C17E8 + 653 * 52, "tr_count": 653, "tm_stride": 36,
                       "tm_lvl": 26, "classes": 0x08474F14,
                       "md": {"SPECIES": 18, "HELD_ITEM": 19, "EXP": 32, "HP_EV": 33, "FRIENDSHIP": 39, "IVS": None,
                              "HP_IV": 48, "ABILITY_NUM": 55, "LEVEL": 64, "HIDDEN_NATURE": 12}},
    "soulgold-gba": {"eng": "e115", "ref": "expansion-1.15.2", "refsym": "soulgold-gba-1.1.4",
                     "pk_size": 96, "lv_off": 80, "sp_base": 0x087D44A8, "sp_stride": 280, "sp_name": 51,
                     "sp_count": 1579, "tr_base": 0x084A4CDC, "tr_count": 948, "tm_stride": 40, "tm_lvl": 28,
                     "classes": 0x0843D33C,
                     # read from SoulGold's own CreateNPCTrainerPartyFromTrainer (0x0808CBFA) SetMonData ids and
                     # CalculateMonStats (0x081EF4F0): one data field added after HELD_ITEM
                     "md": {"SPECIES": 18, "HELD_ITEM": 19, "EXP": None, "HP_EV": 34, "FRIENDSHIP": 40, "IVS": 74,
                            "HP_IV": None, "ABILITY_NUM": 56, "LEVEL": 65, "HIDDEN_NATURE": 12}},
    "elite-redux": {"eng": "er", "ref": "elite-redux", "refsym": "elite-redux-2.65b2",
                    "pk_size": 76, "lv_off": 60, "sp_base": 0x08BF5B0C, "sp_stride": 44, "sp_count": 2901,
                    "md": {"SPECIES": 11, "HELD_ITEM": 12, "EXP": 25, "HP_EV": 26, "FRIENDSHIP": 32, "IVS": None,
                           "HP_IV": 39, "ABILITY_NUM": 46, "LEVEL": 56, "HIDDEN_NATURE": 84}},
}
KEYS = list(CFG)


def proto_enum(fn, prefix):
    out = {}
    for m in re.finditer(r"^\s*(%s\w*)\s*=\s*(\d+)\s*;" % prefix, open(os.path.join(ERCFG, fn)).read(), re.M):
        out.setdefault(m.group(1), int(m.group(2)))
    return out


class XData:
    def __init__(self, key):
        self.key = key
        self.h = hacklist.BYKEY[key]
        self.cfg = CFG[key]
        self.eng = self.cfg["eng"]
        self.rom = open(self.h["plain"], "rb").read()
        self.ref = self.cfg["ref"]
        self.rs = json.load(gzip.open(os.path.join(REFSYM, self.cfg["refsym"] + ".json.gz")))["symbols"]
        self.c = HD.consts(self.ref)        # flags, vars, types, classes from the engine-version source
        if key == "heart-and-soul":
            # the HnS build takes its flags and vars from flags_hns.h / vars_hns.h (include/constants/flags.h #elif)
            cd = os.path.join(HD.REFTREE, self.ref, "include", "constants")
            self.c["flags"] = HD._defines(os.path.join(cd, "flags_hns.h"), "FLAG_")
            self.c["flags"].update({k: v for k, v in HD._defines(os.path.join(cd, "flags_hns.h"), "TRAINER_FLAGS").items()})
            self.c["vars"] = HD._defines(os.path.join(cd, "vars_hns.h"), "VAR_")
            self.flag_src = "heart-and-soul-2.0.6 include/constants/flags_hns.h, vars_hns.h"
        else:
            self.flag_src = "%s include/constants/flags.h, vars.h" % self.ref
        self.sp_base = self.cfg["sp_base"] - GBA
        self.sp_stride = self.cfg["sp_stride"]
        self.sp_how = "H1 (gen3-hacks-h1 sites.json) species table, checked by Bulbasaur/Venusaur/Pikachu/Mewtwo stats"
        self.src = {}
        if self.eng == "er":
            self._er_ids()
        else:
            self._rom_ids()

    # ------------------------------------------------ ids
    def _er_ids(self):
        sp = proto_enum("SpeciesEnum.proto", "SPECIES_")
        mv = proto_enum("MoveEnum.proto", "MOVE_")
        it = proto_enum("ItemEnum.proto", "ITEM_")
        ab = proto_enum("AbilityEnum.proto", "ABILITY_")
        ty = proto_enum("Types.proto", "TYPE_")
        self.sp = {norm(k[8:]): v for k, v in sp.items() if v}
        self.mv = {norm(k[5:]): v for k, v in mv.items() if v}
        self.it = {norm(k[5:]): v for k, v in it.items() if v}
        self.ab = {norm(k[8:]): v for k, v in ab.items() if v}
        # the ROM numbers types as the source tree's include/constants/pokemon.h (TYPE_NORMAL = 0), not Types.proto
        self.types = {v: k[5:].capitalize() for k, v in self.c["pokemon"].items()
                      if re.match(r"^TYPE_[A-Z]+$", k) and k not in ("TYPE_NONE", "TYPE_MYSTERY") and isinstance(v, int)}
        del ty
        self.tid = proto_enum("TrainerEnum.proto", "TRAINER_")
        for k in ("species", "moves", "items", "abilities", "types"):
            self.src[k] = "er-config @3073176 (%s)" % {"species": "SpeciesEnum.proto", "moves": "MoveEnum.proto",
                                                      "items": "ItemEnum.proto", "abilities": "AbilityEnum.proto",
                                                      "types": "Types.proto"}[k]

    def _names_inline(self, first, second, count, alts=(), i0=1):
        for a, b in ((first, second),) + tuple(alts):
            for ea in (g3text.enc(a), g3text.enc(a.upper())):
                eb_up = a.upper() == a
                p = self.rom.find(ea)
                while p >= 0:
                    for s in range(8, 400, 2):
                        dd = g3text.dec(self.rom, p + s, 20)
                        if dd[:1] not in (" ", "") and norm(dd) == norm(b):
                            return {i: g3text.dec(self.rom, p + s * (i - i0), 20) for i in range(1, count) if p + s * (i - i0) >= 0}, \
                                "inline names from 0x%08X stride %d" % (GBA + p, s)
                    p = self.rom.find(ea, p + 1)
                del eb_up
        return None, None

    def _names_ptr(self, first, second, count, i0=1):
        for a in (first, first.upper()):
            p = self.rom.find(g3text.enc(a))
            while p >= 0:
                for r in self._word_refs(GBA + p):
                    for s in range(8, 200, 4):
                        q = struct.unpack_from("<I", self.rom, r + s)[0]
                        if GBA <= q < GBA + len(self.rom) and norm(g3text.dec(self.rom, q - GBA, 20)) == norm(second):
                            out = {}
                            for i in range(1, count):
                                o = r + s * (i - i0)
                                if o < 0 or o + 4 > len(self.rom):
                                    break
                                q = struct.unpack_from("<I", self.rom, o)[0]
                                if GBA <= q < GBA + len(self.rom):
                                    out[i] = g3text.dec(self.rom, q - GBA, 20)
                            return out, "name pointers from 0x%08X stride %d" % (GBA + r, s)
                p = self.rom.find(g3text.enc(a), p + 1)
        return None, None

    def _word_refs(self, v):
        w = struct.pack("<I", v)
        out, p = [], self.rom.find(w)
        while p >= 0:
            if p % 4 == 0:
                out.append(p)
            p = self.rom.find(w, p + 1)
        return out

    def _rom_ids(self):
        c = self.cfg
        self.sp, self.mv, self.it, self.ab = {}, {}, {}, {}
        for i in range(1, c["sp_count"]):
            o = self.sp_base + self.sp_stride * i + c["sp_name"]
            nm = g3text.dec(self.rom, o, 13)
            if nm and "{" not in nm:
                self.sp.setdefault(norm(nm), i)
        self.src["species"] = "the hack's gSpeciesInfo speciesName (0x%08X, stride %d, +%d)" % (
            GBA + self.sp_base, self.sp_stride, c["sp_name"])
        for kind, (a, b, n) in (("moves", ("Pound", "Karate Chop", 1000)), ("items", ("Great Ball", "Ultra Ball", 900)),
                                ("abilities", ("Stench", "Drizzle", 400))):
            i0 = 2 if kind == "items" else 1
            tries = (self._names_inline, self._names_ptr) if kind == "abilities" else (self._names_ptr, self._names_inline)
            names = how = None
            for fn in tries:
                nm2, hw2 = fn(a, b, n, i0=i0)
                if nm2 and sum(1 for x in nm2.values() if x and "{" not in x) > 200:
                    names, how = nm2, hw2
                    break
            if not names:
                raise RuntimeError("%s: %s name table not found" % (self.key, kind))
            d = {}
            for i, nm in names.items():
                if nm and "{" not in nm:
                    d.setdefault(norm(nm), i)
            setattr(self, {"moves": "mv", "items": "it", "abilities": "ab"}[kind], d)
            self.src[kind] = "the hack's own %s names: %s" % (kind, how)
        self.types = {v: k[5:].capitalize() for k, v in self.c["pokemon"].items()
                      if re.match(r"^TYPE_[A-Z]+$", k) and k not in ("TYPE_NONE", "TYPE_MYSTERY", "TYPE_STELLAR")
                      and isinstance(v, int)}
        self.src["types"] = "%s include/constants/pokemon.h (types read from the hack's species table)" % self.ref

    # ------------------------------------------------ species
    def species_stats(self, sp):
        o = self.sp_base + self.sp_stride * sp
        return list(self.rom[o:o + 6])

    def species_types(self, sp):
        o = self.sp_base + self.sp_stride * sp
        return self.rom[o + 6], self.rom[o + 7]

    def species_abilities(self, sp):
        o = self.sp_base + self.sp_stride * sp + 24
        return list(struct.unpack_from("<3H", self.rom, o)) if self.eng == "e115" else None

    def type_names(self):
        return dict(self.types)

    def type_names_rev(self):
        return {v: k for k, v in self.types.items()}

    # ------------------------------------------------ trainers
    def trainerbattles(self):
        if self.eng == "e115":
            return [t for t in s115.trainerbattles(self.rom) if t["tid"] < self.cfg["tr_count"]]
        out = []
        for t in S3.trainerbattles(self.rom):
            t = dict(t)
            t["defeat"] = t["ptrs"][0] if t["type"] == 3 else t["ptrs"][1]
            out.append(t)
        return out

    def event_ptr(self, t):
        return s115.event_ptr(t) if self.eng == "e115" else S3.event_ptr(t)

    def class_names(self):
        if self.eng == "e115":
            b = self.cfg["classes"] - GBA
            n = ((self.rs.get("gTrainerClasses") or {}).get("size") or 2752) // 16
            return {i: g3text.dec(self.rom, b + 16 * i, 13) for i in range(0, max(n, 120))}
        tr = HD.consts(self.ref)["trainers"]
        return {v: k[14:].replace("_", " ") for k, v in tr.items() if k.startswith("TRAINER_CLASS_")}

    def trainer(self, tid):
        if self.eng == "e115":
            c = self.cfg
            o = c["tr_base"] - GBA + 52 * tid
            rec = {"tid": tid, "class": self.rom[o + 28], "name": g3text.dec(self.rom, o + 31, 12),
                   "party_ptr": struct.unpack_from("<I", self.rom, o + 8)[0], "party_size": self.rom[o + 43]}
            p = rec["party_ptr"] - GBA
            rec["species"] = [struct.unpack_from("<H", self.rom, p + c["tm_stride"] * i + 20)[0]
                              for i in range(min(rec["party_size"], 6))] if 0 <= p < len(self.rom) else []
            return rec
        return self.er_trainers().get(tid) or {"tid": tid, "class": None, "name": "?", "species": []}

    def er_trainers(self):
        if hasattr(self, "_ert"):
            return self._ert
        txt = open(os.path.join(ERCFG, "TrainerList.textproto")).read()
        cls = {k: v for k, v in HD.consts(self.ref)["trainers"].items() if k.startswith("TRAINER_CLASS_")}
        out = {}
        for b in re.findall(r"^trainer \{\n(.*?)^\}", txt, re.S | re.M):
            i = re.search(r"^\s*id: (\w+)", b, re.M)
            if not i or i.group(1) not in self.tid:
                continue
            c = re.search(r"^\s*class: (\w+)", b, re.M)
            n = re.search(r'^\s*name: "([^"]*)"', b, re.M)
            ace = re.search(r"^\s*ace \{(.*?)^\s{2}\}", b, re.S | re.M)
            sp = re.findall(r"species: (\w+)", ace.group(1) if ace else b)
            spid = proto_enum("SpeciesEnum.proto", "SPECIES_") if not hasattr(self, "_spe") else self._spe
            self._spe = spid
            out[self.tid[i.group(1)]] = {"tid": self.tid[i.group(1)], "const": i.group(1),
                                         "class": cls.get(c.group(1)) if c else None, "class_name": c and c.group(1),
                                         "name": n.group(1) if n else "?",
                                         "species": [spid[s] for s in sp[:6] if s in spid]}
        self._ert = out
        return out

    def sym(self, name):
        s = self.rs.get(name)
        if s and s.get("addr") and s.get("conf") not in (None, "none", "ambiguous", "conflict"):
            return int(s["addr"], 16)
        return None
