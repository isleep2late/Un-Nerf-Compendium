"""Gen 2 part of w1_sm83.py (lane W1): REMATCH LIVE through the ReadTrainerParty
stub (whole party build: TrainerType4, the block's FixStats) and Crystal's
FACILITYHACKMONS LIVE (UNCBTH_LoadMons, sets copied into the tower's trainer
struct), each compared with livegen.c on the same request."""
import random
import w1_sm83 as W

GEN2_THEMES = [2, 7, 0, 8, 1, 9, 25, 26, 24, 3, 1, 27, 255, 23, 24, 22, 3, 21, 5, 20, 255, 255]
LADDER = [100, 100, 150, 200, 250, 255, 255]


def calc(base, lvl, hp):
    v = ((base + 15) * 2 + 63) * lvl // 100
    v += (lvl + 10) if hp else 5
    return min(v, 999)


def run(mode, rom, sym, table, cases, REQ):
    S_ = W.load_sym(sym)
    R = open(rom, "rb").read()
    T = open(table, "rb").read()
    nsp, osp = T[10] | T[11] << 8, T[16] | T[17] << 8
    BASE = {T[osp + 28 * i]: list(T[osp + 28 * i + 4:osp + 28 * i + 10]) for i in range(nsp)}
    g = lambda n: S_[n][1]
    rng = random.Random(7)
    rows, bad = [], 0
    l255 = R[0x63] == 0xFA if "pokegold" in rom or "pokesilver" in rom else R[0x63] != 0
    for k in range(cases):
        cpu = W.MBC(R, S_)
        cpu.stack_top = 0xC0FE
        W.poison(cpu, rng)
        diffs = []
        if mode == "gen2":
            lead = k % 22
            wins = (k // 22) % 7
            lvl = LADDER[wins] if l255 else 100
            cpu.wr(g("wUNCRematchArmed"), lead + 1)
            cpu.wr(g("wUNCRematchWins") + lead, wins)
            cpu.wr(g("wLinkMode"), 0)
            b, stub = S_["UNCRematchReadPartyStub"]
            # as if called from ReadTrainerParty's first instruction: its return address, then the end marker
            cpu.wr(0x2000, b)
            steps, cyc = cpu.call(b, stub, {}, fake_ret=S_["ReadTrainerParty"][1] + 3)
            req = bytes(cpu.rd(REQ + i) for i in range(36))
            n, out = W.lgrun(table, req)
            if req[:8] != bytes([0, GEN2_THEMES[lead], 255, 6, 0, 0, 0, 0]):
                diffs.append("request head %s" % req[:8].hex())
            cnt = cpu.rd(g("wOTPartyCount"))
            mon1 = g("wOTPartyMon1")
            size = 6
        else:  # tower
            lead, wins = -1, 0
            grp = 1 + k % 10
            lvl = grp * 10
            cpu.wr(0xFF70, 3)
            cpu.wr(g("wBTChoiceOfLvlGroup"), grp)
            b, ent = S_["UNCBTH_LoadMons"]
            de = g("wBT_OTMon1")
            cpu.wr(0xFF70, 3)
            steps, cyc = cpu.call(b, ent, {"d": de >> 8, "e": de & 0xFF})
            cpu.svbk = 2
            req = bytes(cpu.rd(REQ + i) for i in range(36))
            n, out = W.lgrun(table, req)
            if req[:8] != bytes([1, 255, 255, 3, 2, 0, 0, 0]):
                diffs.append("request head %s" % req[:8].hex())
            cpu.svbk = 3
            cnt = 3
            mon1 = de
            size = 3
        if n != size or cnt != size:
            diffs.append("count %d/%d" % (cnt, n))
        stride = 48 if mode == "gen2" else 48 + 11
        for i in range(min(cnt, n)):
            m = out[i * 40:(i + 1) * 40]
            p = bytes(cpu.rd(mon1 + stride * i + j) for j in range(48))
            exp = {"species": m[0], "item": m[14], "moves": [m[6], m[8], m[10], m[12]], "level": lvl,
                   "statexp": [255] * 10, "dvs": [255, 255]}
            got = {"species": p[0], "item": p[1], "moves": list(p[2:6]), "level": p[31],
                   "statexp": list(p[11:21]), "dvs": list(p[21:23])}
            if exp != got:
                diffs.append("member %d %s != %s" % (i, got, exp))
            st = [p[36 + 2 * j] << 8 | p[37 + 2 * j] for j in range(6)]
            bs = BASE[m[0]]
            fs = [calc(bs[0], lvl, True)] + [calc(x, lvl, False) for x in (bs[1], bs[2], bs[5], bs[3], bs[4])]
            if st != fs:
                diffs.append("member %d stats %s != formula %s" % (i, st, fs))
            if (p[34] << 8 | p[35]) != st[0]:
                diffs.append("member %d hp not full" % i)
            for j in range(4):
                if p[2 + j] and not (p[23 + j] & 0x3F):
                    diffs.append("member %d move %d PP 0" % (i, j))
        if mode == "tower":
            sp = [out[i * 40] for i in range(n)]
            it = [out[i * 40 + 14] for i in range(n)]
            if len(set(sp)) != len(sp) or len([x for x in it if x]) != len(set(x for x in it if x)):
                diffs.append("duplicate species/items %s %s" % (sp, it))
        bad += bool(diffs)
        rows.append({"case": k, "leader": lead, "level": lvl, "seed": req[8:12].hex(), "members": cnt,
                     "steps": steps, "t_cycles": cyc, "ok": not diffs, "diffs": diffs[:4]})
    return rows, bad
