import io, os, re, sys, json, warnings, logging
warnings.filterwarnings("ignore")
logging.disable(logging.CRITICAL)
from pyboy import PyBoy

EN = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/oak/en-rby/"
VD = "/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-g123/tools/g1v/"
PRET = "/home/gyarados/AI/pret/"
ROMS = {
    "red": {"old": "/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-g123/work/rb0/pokered.gbc", "new": "/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-g123/work/rb1/pokered.gbc"},
    "yellow": {"old": "/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-g123/work/y0/pokeyellow.gbc", "new": "/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-g123/work/y1/pokeyellow.gbc"},
}
SYMS = {
    "red": {"old": "/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-g123/work/rb0/pokered.sym", "new": "/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-g123/work/rb1/pokered.sym"},
    "yellow": {"old": "/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-g123/work/y0/pokeyellow.sym", "new": "/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-g123/work/y1/pokeyellow.sym"},
}
SYMC = SYMS


def loadsym(path):
    d = {}
    for line in open(path):
        m = re.match(r"([0-9a-f]{2}):([0-9a-f]{4}) (\S+)$", line.strip())
        if m:
            d[m.group(3)] = (int(m.group(1), 16), int(m.group(2), 16))
    return d


def charmap():
    t = {}
    for line in open(PRET + "pokered/constants/charmap.asm"):
        m = re.match(r'\s*charmap\s+"([^"]*)",\s*\$([0-9a-fA-F]{2})', line)
        if m and int(m.group(2), 16) not in t:
            t[int(m.group(2), 16)] = m.group(1)
    t[0x7F] = " "
    return t


CM = charmap()


def dec(bs):
    return "".join(CM.get(b, "{%02x}" % b) for b in bs)


MAPW = {0x00: 10, 0x01: 20, 0x0C: 10, 0x05: 20, 0x28: 5, 0x2A: 4, 0x5E: 14}

R1 = 0x0C
PALLET = 0x00
VIRIDIAN = 0x01
OAKS_LAB = 0x28


class E:
    def __init__(s, game, kind="p", sram=None):
        s.game = game
        s.kind = kind
        s.y = game == "yellow"
        s.S = loadsym(SYMS[game][kind])
        s.SC = s.S
        s.rom = ROMS[game][kind]
        s.rf = io.BytesIO(sram if sram is not None else b"\x00" * 0x8000)
        s.pb = PyBoy(s.rom, window="null", sound_emulated=False, ram_file=s.rf, log_level="ERROR")
        s.m = s.pb.memory
        s.fr = 0

    def A(s, n):
        return s.S[n][1]

    def r(s, n, o=0):
        return s.m[s.A(n) + o]

    def rn(s, n, k, o=0):
        a = s.A(n) + o
        return bytes(s.m[a + i] for i in range(k))

    def w(s, n, v, o=0):
        if isinstance(v, int):
            v = [v]
        a = s.A(n) + o
        for i, b in enumerate(v):
            s.m[a + i] = b

    def tick(s, n=1):
        for _ in range(n):
            s.pb.tick(1, False)
        s.fr += n

    def press(s, key, hold=4, after=12):
        s.pb.button_press(key)
        s.tick(hold)
        s.pb.button_release(key)
        s.tick(after)

    def state(s):
        b = io.BytesIO()
        s.pb.save_state(b)
        return b.getvalue()

    def load(s, st):
        s.pb.load_state(io.BytesIO(st))

    def sram_out(s):
        b = io.BytesIO()
        s.pb.stop(save=True, ram_file=b)
        return b.getvalue()

    def screen(s):
        a = s.A("wTileMap")
        return bytes(s.m[a + i] for i in range(360))

    def row(s, y):
        a = s.A("wTileMap") + y * 20
        return bytes(s.m[a + i] for i in range(20))

    def box(s):
        return (s.row(14)[1:19], s.row(16)[1:19])

    def free(s):
        return s.r("wJoyIgnore") == 0 and s.r("wIsInBattle") == 0 and s.r("wWalkCounter") == 0 and s.r("hWY") != 0

    def settle(s, lim=900):
        for _ in range(lim):
            s.tick(1)
            if s.free():
                s.tick(8)
                if s.free():
                    return True
        return False

    def pos(s):
        return (s.r("wCurMap"), s.r("wXCoord"), s.r("wYCoord"))

    def newgame(s):
        s.tick(300)
        nn = bytes([0x8D, 0x84, 0x96, 0x7F, 0x8D, 0x80, 0x8C, 0x84])
        for i in range(4000):
            sc = s.screen()
            if nn in sc:
                s.tick(10)
                s.press("down", 4, 8)
                s.press("a", 4, 30)
                continue
            s.press("start" if i % 4 == 0 else "a", 4, 8)
            if i > 40 and s.r("wCurMap") == 0x26 and s.r("wJoyIgnore") == 0 and s.r("wPlayerName") != 0x50 and s.m[0xFF4A] >= 0x90:
                s.tick(120)
                if s.r("wJoyIgnore") == 0 and s.r("wCurMap") == 0x26 and s.m[0xFF4A] >= 0x90:
                    break
        else:
            raise RuntimeError("newgame")
        for _ in range(6):
            s.press("b", 4, 10)
        s.settle()
        s.w("wOptions", 0xC1)

    def setev(s, name, on=1, consts=None):
        e = consts[name]
        a = s.A("wEventFlags") + (e >> 3)
        v = s.m[a]
        s.m[a] = (v | (1 << (e & 7))) if on else (v & ~(1 << (e & 7)) & 0xFF)

    def getev(s, e):
        return (s.m[s.A("wEventFlags") + (e >> 3)] >> (e & 7)) & 1

    def warpto(s, mp, x, y, width=None):
        wd = width if width is not None else MAPW[mp]
        p = s.A("wOverworldMap") + ((y >> 1) + 1) * (wd + 6) + (x >> 1) + 1
        s.w("wCurrentTileBlockMapViewPointer", [p & 255, p >> 8])
        s.w("wYCoord", y)
        s.w("wXCoord", x)
        s.w("wYBlockCoord", y & 1)
        s.w("wXBlockCoord", x & 1)
        s.w("wDestinationWarpID", 0xFF)
        s.m[s.A("hWarpDestinationMap")] = mp
        s.w("wLastMap", mp)
        s.w("wStatusFlags3", s.r("wStatusFlags3") | 8)
        s.tick(60)
        return s.settle()

    def face_and_step(s, d, frames=None):
        before = s.pos()
        s.pb.button_press(d)
        s.tick(frames or 18)
        s.pb.button_release(d)
        for _ in range(200):
            s.tick(1)
            if s.r("wWalkCounter") == 0 and s.r("wIsInBattle") == 0 and s.r("wJoyIgnore") == 0:
                break
            if s.r("wIsInBattle"):
                break
        return before, s.pos()


def mon_bytes(e, base, i, size):
    a = e.A(base) + size * i
    return bytes(e.m[a + j] for j in range(size))


def consts_from(path, prefix_re):
    d = {}
    n = 0
    for line in open(path):
        line = line.split(";")[0].strip()
        m = re.match(r"const_def\s*(\S*)", line)
        if m:
            n = int(m.group(1).replace("$", "0x"), 0) if m.group(1) else 0
            continue
        m = re.match(r"const\s+(\w+)", line)
        if m:
            d[m.group(1)] = n
            n += 1
            continue
        m = re.match(r"const_skip", line)
        if m:
            n += 1
    return d


MOVEC = consts_from(PRET + "pokered/constants/move_constants.asm", "")
MOVEC["NO_MOVE"] = 0
MONC = consts_from(PRET + "pokered/constants/pokemon_constants.asm", "")


class Rom:
    def __init__(s, game, kind="p"):
        s.d = open(ROMS[game][kind], "rb").read()
        s.S = loadsym(SYMS[game][kind])
        s.y = game == "yellow"

    def at(s, bank, addr, n=1):
        o = addr if bank == 0 else bank * 0x4000 + (addr - 0x4000)
        return s.d[o:o + n]

    def sym(s, name, n=1):
        b, a = s.S[name]
        return s.at(b, a, n)

    def dex(s, sp):
        return s.sym("PokedexOrder", 256)[sp - 1]

    def base(s, sp):
        dx = s.dex(sp)
        if dx == 151 and not s.y:
            return s.sym("MewBaseStats", 28)
        b, a = s.S["BaseStats"]
        return s.at(b, a + 28 * (dx - 1), 28)

    def pp(s, mv):
        if mv == 0:
            return 0
        b, a = s.S["Moves"]
        return s.at(b, a + 6 * (mv - 1), 6)[5]


def growth_exp(g, n):
    if g == 0:
        return n ** 3
    if g == 3:
        return 6 * n ** 3 // 5 - 15 * n * n + 100 * n - 140
    if g == 4:
        return 4 * n ** 3 // 5
    if g == 5:
        return 5 * n ** 3 // 4
    raise ValueError(g)


def statexp_bonus(se):
    b = 0
    while b < 255 and b * b < se:
        b += 1
    return b // 4


def dvs_of(d0, d1):
    atk, de, sp, sc = d0 >> 4, d0 & 15, d1 >> 4, d1 & 15
    hp = ((atk & 1) << 3) | ((de & 1) << 2) | ((sp & 1) << 1) | (sc & 1)
    return [hp, atk, de, sp, sc]


def calc_stats(rom, sp, lvl, d0, d1, se):
    bs = rom.base(sp)
    base = [bs[1], bs[2], bs[3], bs[4], bs[5]]
    dv = dvs_of(d0, d1)
    out = []
    for i in range(5):
        v = ((base[i] + dv[i]) * 2 + statexp_bonus(se[i])) * lvl // 100
        out.append(v + (lvl + 10 if i == 0 else 5))
    return out


def write_party(e, rom, mons):
    e.w("wPartyCount", len(mons))
    for i in range(7):
        e.w("wPartySpecies", mons[i][0] if i < len(mons) else 0xFF, i)
    pid = [e.r("wPlayerID"), e.r("wPlayerID", 1)]
    for i, (sp, lvl, mv, d0, d1, se) in enumerate(mons):
        mv = (list(mv) + [0, 0, 0, 0])[:4]
        bs = rom.base(sp)
        st = calc_stats(rom, sp, lvl, d0, d1, [se] * 5)
        ex = growth_exp(bs[19], lvl)
        d = [0] * 44
        d[0] = sp
        d[1], d[2] = st[0] >> 8, st[0] & 255
        d[3] = lvl
        d[5], d[6], d[7] = bs[6], bs[7], bs[8]
        d[8:12] = mv
        d[12:14] = pid
        d[14:17] = [ex >> 16, (ex >> 8) & 255, ex & 255]
        for j in range(5):
            d[17 + 2 * j], d[18 + 2 * j] = se >> 8, se & 255
        d[27], d[28] = d0, d1
        d[29:33] = [rom.pp(m) for m in mv]
        d[33] = lvl
        for j in range(5):
            d[34 + 2 * j], d[35 + 2 * j] = st[j] >> 8, st[j] & 255
        a = e.A("wPartyMons") + 44 * i
        for j, b in enumerate(d):
            e.m[a + j] = b
        for j in range(11):
            e.m[e.A("wPartyMonOT") + 11 * i + j] = e.r("wPlayerName", j)
            e.m[e.A("wPartyMonNicks") + 11 * i + j] = 0x80 + i if j == 0 else 0x50


def write_bag(e, items):
    e.w("wNumBagItems", len(items))
    a = e.A("wBagItems")
    for i, (it, q) in enumerate(items):
        e.m[a + 2 * i] = it
        e.m[a + 2 * i + 1] = q
    e.m[a + 2 * len(items)] = 0xFF


def set_dex(e, owned, seen=None):
    seen = owned if seen is None else seen
    for i in range(19):
        o = s_ = 0
        for j in range(8):
            if i * 8 + j < owned:
                o |= 1 << j
            if i * 8 + j < seen:
                s_ |= 1 << j
        e.w("wPokedexOwned", o, i)
        e.w("wPokedexSeen", s_, i)


def set_ev(e, ev, on=1):
    a = e.A("wEventFlags") + (ev >> 3)
    e.m[a] = (e.m[a] | (1 << (ev & 7))) if on else (e.m[a] & ~(1 << (ev & 7)) & 0xFF)


def set_toggle(e, t, hidden):
    a = e.A("wToggleableObjectFlags") + (t >> 3)
    e.m[a] = (e.m[a] | (1 << (t & 7))) if hidden else (e.m[a] & ~(1 << (t & 7)) & 0xFF)


EVR = {"EVENT_UNNERF_OAK_BATTLE": 0x5E9, "EVENT_FOLLOWED_OAK_INTO_LAB": 0x0, "EVENT_FOLLOWED_OAK_INTO_LAB_2": 0x20, "EVENT_OAK_ASKED_TO_CHOOSE_MON": 0x21,
       "EVENT_GOT_STARTER": 0x22, "EVENT_BATTLED_RIVAL_IN_OAKS_LAB": 0x23, "EVENT_GOT_OAKS_PARCEL": 0x39, "EVENT_OAK_GOT_PARCEL": 0x38, "EVENT_GOT_POKEDEX": 0x25,
       "EVENT_PALLET_AFTER_GETTING_POKEBALLS": 0x6, "EVENT_PALLET_AFTER_GETTING_POKEBALLS_2": 0x26, "EVENT_GOT_POKEBALLS_FROM_OAK": 0x24,
       "EVENT_BEAT_ROUTE22_RIVAL_1ST_BATTLE": 0x525, "EVENT_OAK_APPEARED_IN_PALLET": 0x27, "EVENT_BEAT_CHAMPION_RIVAL": 0x901, "EVENT_BEAT_LANCE": 0x8FE}
TOGR = {"red": {"RIVAL": 0x2A, "OAK1": 0x2E, "OAK2": 0x31, "PALLETOAK": 0x0, "CHAMPOAK": 0xD6},
        "yellow": {"RIVAL": 0x2B, "OAK1": 0x2D, "OAK2": 0x30, "PALLETOAK": 0x0, "CHAMPOAK": 0xDE}}
TOGR["blue"] = TOGR["red"]
NOOP = {"red": 18, "blue": 18, "yellow": 22}
STARTERS = {"red": [0x99, 0xB0, 0xB1], "blue": [0x99, 0xB0, 0xB1], "yellow": [0x54]}


def story_done(e, hof, owned=150):
    g = e.game
    for k, v in EVR.items():
        if k not in ("EVENT_UNNERF_OAK_BATTLE",):
            set_ev(e, v, 1)
    e.w("wStatusFlags4", e.r("wStatusFlags4") | 8)
    e.w("wOaksLabCurScript", NOOP[g])
    t = TOGR[g]
    set_toggle(e, t["RIVAL"], 1)
    set_toggle(e, t["OAK1"], 0)
    set_toggle(e, t["OAK2"], 1)
    set_toggle(e, t["PALLETOAK"], 1)
    e.w("wNumHoFTeams", hof)
    set_dex(e, owned)
