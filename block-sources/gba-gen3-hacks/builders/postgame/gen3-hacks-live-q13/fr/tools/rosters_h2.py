"""H2: REMATCH rosters read from each hack's own data (trainer table, party species types, map scripts).
Gym Leaders = the leader whose talk script gives a badge (setflag 0x820-0x827) or a Leader-class trainer whose
talk script battles with a continue-script trainerbattle and gives a TM; Elite Four / Champion = every
trainerbattle of an Elite Four / Champion class trainer on a reachable map. Output: build/rosters.json."""
import json, os, struct, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
import h2lib as L
import badges as B

TYPES = {0: "Normal", 1: "Fighting", 2: "Flying", 3: "Poison", 4: "Ground", 5: "Rock", 6: "Bug", 7: "Ghost", 8: "Steel",
         10: "Fire", 11: "Water", 12: "Grass", 13: "Electric", 14: "Psychic", 15: "Ice", 16: "Dragon", 17: "Dark",
         9: "Fairy", 23: "Fairy"}
GEN3 = set(TYPES.values()) - {"Fairy"}
# Unbound (and + Z-A Megas): its gym talk scripts pick the trainer id by difficulty with a callnative
# (setvar 0x8000 <gym>; callnative; trainerbattle with VAR_RESULT); the three difficulty entries of gym k are
# trainers 719+3k..721+3k (names and parties read from the table; checked: gym 3 <-> Alice, badge 0x822).
UNBOUND_GYM_BASE = 719


def items_ptr(rom):
    clean, funcs, syms = L.retail()
    v = L.hack_lit(rom, "ItemId_GetPocket", syms["gItems"]) or L.hack_lit(rom, "ItemId_GetId", syms["gItems"])
    return v or syms["gItems"]


def item_pocket(rom, ip, item):
    return rom[ip - L.GBA + 44 * item + 26]


def theme(rom, bs, tids, T):
    c = Counter()
    for t in tids:
        for sp, lv in L.party_species(rom, T[t]):
            if 0 < sp < 2000:
                t1, t2 = L.species_types(rom, bs, sp)
                c[t1] += 2
                if t2 != t1:
                    c[t2] += 1
    ranked = [(TYPES.get(k, "?%d" % k), n) for k, n in c.most_common()]
    first = ranked[0][0] if ranked else None
    usable = [k for k, n in ranked if k in GEN3]
    return first, (usable[0] if usable else None), ranked[:4]


def survey_all_tb(rom, maps, T, R, only):
    out = {}
    for g, n, k, e, s in L.every_script(rom, maps):
        if (g, n) != only or k != "objects":
            continue
        for o, op, b in L.disasm_script(rom, s, limit=400):
            if b and op == 0x5C:
                t = struct.unpack_from("<H", b, 2)[0]
                if t in T and T[t]["size"] >= 6:
                    d = out.setdefault(s, {"name": T[t]["name"], "entry": s, "tids": []})
                    d["tids"].append(t)
    return list(out.values())


def coord_site(rom, b, T, name):
    """X1: a step-trigger leader: {entry, badge_flag, tb_off, tb_hex, tid}: the trigger script's entry (wrapped by
    REMATCH) and the leader's own trainerbattle (the first one in the badge record whose trainer has the leader's
    name, no-intro type 3)."""
    for off, typ, ts in b["tbs"]:
        o = int(off, 16)
        if typ == 3 and ts and isinstance(ts[0], int) and ts[0] in T and T[ts[0]]["name"] == name:
            return {"entry": b["entry"], "badge_flag": b["badges"][0], "tb_off": o,
                    "tb_hex": rom[o:o + L.TB_LEN[3]].hex(), "tid": ts[0]}
    return None


def derive(h, survey, badges):
    rom = L.rd(h["plain"])
    T = {t["id"]: t for t in L.trainers(rom)}
    bs = L.base_stats_ptr(rom)
    ip = items_ptr(rom)
    maps = L.all_maps(rom, L.map_groups(rom))
    R = L.reachable(rom, maps, (4, 1))
    leaders, notes, seen_entries = [], [], set()
    coord_leaders = []   # X1: added at the end, only for leaders no talk script (badge, hall) covers

    def tm_of(gives):
        for it in gives:
            if 0 < it < 2000 and not 339 <= it <= 346 and item_pocket(rom, ip, it) == 4:
                return it
        return None

    # gyms by badge
    for b in sorted(badges, key=lambda x: x["badges"][0]):
        if len(b["badges"]) != 1 or tuple(b["map"]) not in R:
            continue
        k = b["badges"][0] - 0x820
        tids = [t for _, _, ts in b["tbs"] for t in ts if isinstance(t, int) and t in T and T[t]["size"] > 1]
        if h["key"].startswith("unbound") and any(isinstance(t, str) for _, _, ts in b["tbs"] for t in ts):
            tids = [UNBOUND_GYM_BASE + 3 * k + d for d in range(3)]
        if not tids:
            continue
        name = Counter(T[t]["name"] for t in tids).most_common(1)[0][0]
        if b["kind"] == "coords":
            # X1: a leader met through a step trigger. The trigger's first checkflag/goto_if is its "already done"
            # exit; REMATCH wraps that goto_if target (pointer swap) and replays the leader's own trainerbattle.
            cs = coord_site(rom, b, T, name)
            if cs and not any(c["name"] == name for c in coord_leaders):
                ltids = [t for t in tids if T[t]["name"] == name]
                coord_leaders.append({"name": name, "role": "gym", "badge": k + 1, "tids": ltids, "entries": [], "coord": cs,
                                "map": b["map"], "tm": tm_of(b["gives"]),
                                "how": "badge 0x%X, step trigger (X1: wrapper at the trigger script entry)" % (0x820 + k)})
            elif not cs:
                notes.append("%s (badge %d, map %s): met through a coord trigger without its own no-intro trainerbattle; no rematch site" %
                             (name, k + 1, b["map"]))
            continue
        if b["kind"] != "objects":
            notes.append("%s (badge %d, map %s): met through a %s trigger, not a talk script; no rematch site" %
                         (name, k + 1, b["map"], b["kind"][:-1]))
            continue
        if b["entry"] in seen_entries or any(l["name"] == name and l["role"] == "gym" for l in leaders):
            continue
        seen_entries.add(b["entry"])
        leaders.append({"name": name, "role": "gym", "badge": k + 1, "tids": tids, "entries": [b["entry"]],
                        "map": b["map"], "tm": tm_of(b["gives"]), "how": "badge 0x%X" % (0x820 + k)})
    # Leader-class talk scripts that give a TM after their battle (badge given elsewhere); only when the badge
    # scripts gave fewer than eight leaders
    for t in survey["tb"] if sum(1 for l in leaders if l["role"] == "gym") < 8 else []:
        if t["role"] != "gym" or t["kind"] != "objects" or tuple(t["map"]) not in R:
            continue
        name = t["name"]
        if any(l["name"] == name and l["role"] == "gym" for l in leaders) or t["entry"] in seen_entries:
            continue
        tm = tm_of(t["gives"])
        seen_entries.add(t["entry"])
        leaders.append({"name": name, "role": "gym", "badge": None, "tids": [t["tid"]], "entries": [t["entry"]],
                        "map": t["map"], "tm": tm, "how": "Leader class, continue-script battle, gives TM"})
    # league: the maps holding a battle of a retail league slot (trainers 410-413, 438-440)
    league_maps = {tuple(t["map"]) for t in survey["tb"] if t["tid"] in (410, 411, 412, 413, 438, 439, 440)
                   and tuple(t["map"]) in R}
    for t in survey["tb"]:
        if t["role"] == "elite4" and tuple(t["map"]) in R and any(
                t["map"][0] == g and 0 < n - t["map"][1] <= 5 for g, n in league_maps):
            league_maps.add(tuple(t["map"]))
    for role in ("elite4", "champion"):
        groups = {}
        for t in survey["tb"]:
            if t["role"] != role or tuple(t["map"]) not in league_maps:
                continue
            nm = "Champion" if role == "champion" else (t["name"] or "Elite Four")
            groups.setdefault(nm, []).append(t)
        for nm, ts in groups.items():
            offs = sorted({t["off"] for t in ts})
            leaders.append({"name": nm, "role": role, "tids": sorted({t["tid"] for t in ts}), "sites": offs,
                            "map": ts[0]["map"], "tm": None, "how": "%s class trainerbattle sites" % role})
    # Unbound league: var-fed trainerbattles (setvar 0x8000 k; callnative; trainerbattle VAR_RESULT) in the
    # league rooms [1,75]-[1,79]
    if h["key"].startswith("unbound"):
        E4 = {1: "Moleman", 2: "Elias", 3: "Arabella", 4: "Penny"}
        ids = {1: [410, 704, 705, 706], 2: [411, 707, 708, 709], 3: [412, 710, 711, 712], 4: [413, 713, 714, 715]}
        for g, n, kk, e, s in L.every_script(rom, maps):
            if g != 1 or not 75 <= n <= 79:
                continue
            cmds = sorted(L.disasm_script(rom, s, limit=600))
            for i, (o, op, b) in enumerate(cmds):
                if not (b and op == 0x5C and struct.unpack_from("<H", b, 2)[0] == 0x800D):
                    continue
                prev = [bb for oo, p, bb in cmds[max(0, i - 3):i] if bb and p == 0x16 and bb[1:3] == b"\x00\x80"]
                k = struct.unpack_from("<H", prev[-1], 3)[0] if prev else None
                if n < 79 and k in E4:
                    nm, role, tids = E4[k], "elite4", ids[k]
                else:
                    nm, role, tids = "Champion", "champion", []
                ex = [l for l in leaders if l["name"] == nm and l["role"] == role]
                if ex:
                    if o not in ex[0]["sites"]:
                        ex[0]["sites"].append(o)
                else:
                    leaders.append({"name": nm, "role": role, "tids": tids, "sites": [o], "map": [g, n], "tm": None,
                                    "how": "league room trainerbattle fed by VAR_RESULT"})
    # Odyssey: no Elite Four or Champion; its gym leaders stand in its own post-game hall (map 2.1) and are
    # talked to there (class shown as a custom "Trainer" class)
    if h["key"] == "odyssey":
        hall = {}
        for t in survey_all_tb(rom, maps, T, R, (2, 1)):
            hall.setdefault(t["name"], t)
        for nm, t in hall.items():
            if any(l["name"] == nm for l in leaders):
                l0 = [l for l in leaders if l["name"] == nm][0]
                l0["entries"].append(t["entry"])
                l0["tids"] = sorted(set(l0["tids"] + t["tids"]))
                continue
            leaders.append({"name": nm, "role": "gym", "badge": None, "tids": t["tids"], "entries": [t["entry"]],
                            "map": [2, 1], "tm": None, "how": "Odyssey post-game hall talk script"})
        notes.append("Odyssey has no Elite Four or Champion: its last battle is a story event that does not repeat, "
                     "so REMATCH covers the gym leaders only; game clear is still FLAG_SYS_GAME_CLEAR (its Hall of "
                     "Fame special on map 1.74)")
    for c in coord_leaders:
        if not any(l["name"] == c["name"] for l in leaders):
            leaders.append(c)
    notes = [n for n in notes if not any(n.startswith(l["name"] + " (") for l in leaders)]
    for l in leaders:
        if l["role"] == "champion":
            l["theme"] = None
            l["theme_note"] = "mixed (Champion)"
        else:
            first, usable, ranked = theme(rom, bs, [t for t in l["tids"] if t in T], T)
            l["theme"] = usable
            l["theme_note"] = "hack party types %s" % ranked + (
                "; theme %s is not a Gen 3 type in the generator's dex, next type %s used" % (first, usable)
                if first != usable else "")
        l["key"] = (l["role"] + "_" + "".join(c for c in l["name"].lower() if c.isalnum()))[:24]
    return leaders, notes


if __name__ == "__main__":
    sv = json.load(open(os.path.join(L.H2, "build", "survey.json")))
    bd = json.load(open(os.path.join(L.H2, "build", "badges.json")))
    out = {}
    for h in L.hacks_fr():
        ls, notes = derive(h, sv[h["key"]], bd[h["key"]])
        out[h["key"]] = {"leaders": ls, "notes": notes}
        print("==", h["key"], len(ls))
        for l in ls:
            print("   %-8s %-12s tids %s tm %s theme %s entries %s sites %s" % (
                l["role"], l["name"], l["tids"][:4], l["tm"], l["theme"], [hex(x) for x in l.get("entries", [])],
                [hex(x) for x in l.get("sites", [])][:3]))
        for n in notes:
            print("   note:", n)
    json.dump(out, open(os.path.join(L.H2, "build", "rosters.json"), "w"), indent=1)
