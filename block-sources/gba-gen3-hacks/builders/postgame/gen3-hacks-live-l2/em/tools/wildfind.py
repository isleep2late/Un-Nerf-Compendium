"""UNTESTED DRAFT (lane K2). Battle Pike / Battle Pyramid wild-generation functions of an Emerald-based hack, found
from their callers when the refsym table has none (Seaglass, TRE Johto, Super MarioMon).

The facility encounter callers are StandardWildEncounter and SweetScentWildEncounter (expansion
src/wild_encounter.c at 1.5.3 / 1.6.2 / 1.9.2): both call GetBattlePikeWildMonHeaderId (refsym), then
TryGenerateWildMon followed by TryGenerateBattlePikeWildMon(TRUE/FALSE) for the Pike, and TryGenerateWildMon
followed by GenerateBattlePyramidWildMon for the Pyramid. So:
  * the callers are the functions holding a BL to GetBattlePikeWildMonHeaderId outside the Pike generator itself;
  * the candidates are the BL targets that come right after a BL to TryGenerateWildMon in BOTH callers and are
    called from nowhere else (BattleSetup_StartWildBattle, also right after it on the sweet-scent path, is);
  * the Pyramid generator is the candidate that calls SetFacilityPtrsGetLevel (it does in the source, to read
    the facility level); the Pike generator is the one other candidate.
Every step must give exactly one answer or the finder raises."""
import struct

GBA = 0x08000000


def bl_at(rom, o):
    h1, h2 = struct.unpack_from("<HH", rom, o)
    if (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800:
        off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
        if off & 0x400000:
            off -= 0x800000
        return GBA + o + 4 + off
    return None


def callers(rom, t, lim=0x01000000):
    return [GBA + o for o in range(0, min(len(rom), lim) - 4, 2) if bl_at(rom, o) == t]


def fstart(rom, a):
    o = a - GBA
    while o > 0:
        if (struct.unpack_from("<H", rom, o)[0] & 0xFF00) == 0xB500:
            return GBA + o
        o -= 2
    return None


def bls(rom, start, n):
    out = []
    for i in range(start - GBA, start - GBA + n, 2):
        t = bl_at(rom, i)
        if t:
            out.append((GBA + i, t))
    return out


def find(hd, sym):
    """sym(name) -> address or None (refsym). Returns ({name: addr}, evidence)."""
    rom = hd.rom
    hdr, tgw, sfp = sym("GetBattlePikeWildMonHeaderId"), sym("TryGenerateWildMon"), sym("SetFacilityPtrsGetLevel")
    if not (hdr and sfp):
        raise ValueError("GetBattlePikeWildMonHeaderId / SetFacilityPtrsGetLevel not in refsym")
    fns = sorted({fstart(rom, c) for c in callers(rom, hdr)})
    if not tgw and sym("TryGenerateBattlePikeWildMon"):
        # Inclement: no refsym TryGenerateWildMon; it is the BL right before the (refsym) Pike generator's call
        pk = sym("TryGenerateBattlePikeWildMon")
        prev = {s2[i][1] for f in fns for s2 in [bls(rom, f, 0x400)] for i in range(len(s2) - 1) if s2[i + 1][1] == pk}
        if len(prev) != 1:
            raise ValueError("TryGenerateWildMon: %d candidates" % len(prev))
        tgw = prev.pop()
    if not tgw:
        raise ValueError("TryGenerateWildMon not in refsym")
    cand = {}
    for f in fns:
        seq = bls(rom, f, 0x400)
        after = set()
        for i, (a, t) in enumerate(seq[:-1]):
            if t == tgw:
                after.add(seq[i + 1][1])
        cand[f] = after
    users = [f for f in fns if any(t == tgw for _, t in bls(rom, f, 0x400))]
    if len(users) != 2:
        raise ValueError("%d encounter functions call GetBattlePikeWildMonHeaderId and TryGenerateWildMon" % len(users))
    # a generator is called only from the encounter functions (BattleSetup_StartWildBattle, also called right
    # after TryGenerateWildMon in the sweet-scent path, has callers elsewhere)
    common = {c for c in set.intersection(*[cand[f] for f in users])
              if {fstart(rom, x) for x in callers(rom, c)} <= set(users)}
    pyr = [c for c in common if any(t == sfp for _, t in bls(rom, c, 0x300))]
    if len(pyr) != 1:
        raise ValueError("Pyramid generator: %d candidates" % len(pyr))
    pike = sorted(common - set(pyr))
    if len(pike) != 1:
        raise ValueError("Pike generator: %d candidates" % len(pike))
    pike = pike[0]
    ev = {"encounter_functions": ["0x%08X" % f for f in users],
          "TryGenerateBattlePikeWildMon": "0x%08X: the other BL right after TryGenerateWildMon in both encounter "
                                          "functions" % pike,
          "GenerateBattlePyramidWildMon": "0x%08X: BL right after TryGenerateWildMon in both encounter functions; "
                                          "calls SetFacilityPtrsGetLevel" % pyr[0]}
    return {"TryGenerateBattlePikeWildMon": pike, "GenerateBattlePyramidWildMon": pyr[0]}, ev
