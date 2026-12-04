#!/usr/bin/env python3
"""w1_sm83.py (lane W1-gen1-2): run the LIVE hook of a built Gen 1 / Gen 2 ROM
plus the generator on the host CPU interpreter of rematch/livegen/check_sm83.py
(CPU instructions only; flat 64 KB memory plus MBC ROM-bank switching; no
hardware, no video, no sound, no emulator), then compare the party the hook
wrote with livegen.c (build/lgrun) run on the same request and seed.

  w1_sm83.py gen1 <rom> <sym> <table.lgt> <cases>
  w1_sm83.py gen2 <rom> <sym> <table.lgt> <cases>
  w1_sm83.py tower <rom> <sym> <table.lgt> <cases>     (Crystal FACILITYHACKMONS)
Writes one JSON line per case and a summary; exit 1 on any difference.
"""
import json, os, random, subprocess, sys
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/livegen")
import check_sm83 as S  # noqa: E402

LGRUN = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/livegen/build/lgrun"
GEN1_THEMES = [(5, 4), (0x15, 255), (0x17, 255), (0x16, 3), (3, 255), (0x18, 255), (0x14, 255), (4, 5),
               (0x19, 0x15), (1, 5), (8, 3), (0x1A, 2), (255, 255)]


class Fault(Exception):
    pass


class MBC(S.CPU):
    def __init__(self, rom, sym):
        self.rom = rom
        self.mem = bytearray(0x10000)
        self.mem[0:0x8000] = rom[:0x8000]
        self.sym = sym
        self.bank = 1
        self.svbk = 1
        self.wbanks = {b: bytearray(0x1000) for b in range(1, 8)}
        self.bad_w, self.bad_r = set(), set()
        self.cycles = 0

    def rd(self, addr):
        addr &= 0xFFFF
        if 0xD000 <= addr < 0xE000:
            return self.wbanks[self.svbk][addr - 0xD000]
        return self.mem[addr]

    def fetch(self):
        v = self.rd(self.pc)
        self.pc = (self.pc + 1) & 0xFFFF
        return v

    def wr(self, addr, v):
        addr &= 0xFFFF
        v &= 0xFF
        if addr < 0x8000:
            if 0x3000 <= addr < 0x4000 and v == 0:
                return  # MBC5 high bank bit
            if 0x2000 <= addr < 0x4000:
                b = (v if v else 1) % (len(self.rom) // 0x4000)
                self.bank = b
                self.mem[0x4000:0x8000] = self.rom[b * 0x4000:(b + 1) * 0x4000]
            return
        if 0xD000 <= addr < 0xE000:
            self.wbanks[self.svbk][addr - 0xD000] = v
            return
        if addr == 0xFF70:
            self.svbk = (v & 7) or 1
        self.mem[addr] = v

    def call(self, bank, pc, regs, max_steps=120_000_000, fake_ret=None):
        self.wr(0x2000, bank)
        for nm in ("hLoadedROMBank", "hROMBank", "H_LOADEDROMBANK"):
            if nm in self.sym:
                self.mem[self.sym[nm][1]] = bank
        self.sp = getattr(self, 'stack_top', 0xDFF0)
        sp0 = self.sp
        self.sp -= 2
        self.wr(self.sp, 0)
        self.wr(self.sp + 1, 0)
        if fake_ret is not None:
            self.sp -= 2
            self.wr(self.sp, fake_ret & 0xFF)
            self.wr(self.sp + 1, fake_ret >> 8)
        self.pc = pc
        self.r = [0] * 8
        self.f = 0
        self.a = regs.get("a", 0)
        for k, i in (("b", 0), ("c", 1), ("d", 2), ("e", 3), ("h", 4), ("l", 5)):
            self.r[i] = regs.get(k, 0)
        steps = 0
        self.minsp = self.sp
        c0 = self.cycles
        while not (self.pc == 0 and self.sp == sp0):
            op = self.rd(self.pc)
            if op in (0x76, 0x10, 0xF3) and False:
                raise Fault("halt/stop")
            self.step()
            steps += 1
            if steps > max_steps:
                raise Fault("step limit at %04x bank %02x" % (self.pc, self.bank))
        return steps, self.cycles - c0

    def step(self):
        op = self.rd(self.pc)
        if op in (0xF3, 0xFB):  # di / ei: no interrupts on this host CPU
            self.pc = (self.pc + 1) & 0xFFFF
            self.cycles += 4
            return
        if op & 0xC7 == 0xC7:  # rst n
            self.pc = (self.pc + 1) & 0xFFFF
            self.push(self.pc)
            self.pc = op & 0x38
            self.cycles += 16
            return
        S.CPU.step(self)

    # check_sm83.CPU reads memory through get/put/rd/wr; registers as there
    def r8(self, a):
        return self.rd(a)

    def r16(self, a):
        return self.rd(a) | self.rd(a + 1) << 8


def load_sym(p):
    d = {}
    for line in open(p, errors="replace"):
        parts = line.split()
        if len(parts) == 2 and ":" in parts[0]:
            b, a = parts[0].split(":")
            try:
                d[parts[1]] = (int(b, 16), int(a, 16))
            except ValueError:
                pass
    return d


def lgrun(table, req):
    """livegen.c on this exact request: lgrun takes the fields as arguments"""
    seed = int.from_bytes(req[8:12], "little")
    out = subprocess.run([LGRUN, table, str(req[0]), str(req[1]), str(req[2]), str(req[3]), str(req[4]),
                          str(req[5]), str(seed), "1"], capture_output=True, check=True).stdout
    return out[0], out[1:]


def gen1_calc(base, lvl, hp):
    v = ((base + 15) * 2 + 63) * lvl // 100
    v += (lvl + 10) if hp else 5
    return min(v, 999)


def poison(cpu, rng):
    for a in range(0xC000, 0xD000):
        cpu.mem[a] = rng.randrange(256)
    for b in cpu.wbanks.values():
        for i in range(0x1000):
            b[i] = rng.randrange(256)
    for a in range(0xFF80, 0xFFFF):
        cpu.mem[a] = rng.randrange(256)
    cpu.mem[0xFF04] = rng.randrange(256)


def run_gen1(rom, sym, table, cases, seed0=1):
    S_ = load_sym(sym)
    R = open(rom, "rb").read()
    b, live = S_["UncRematchLiveParty"]
    LVL = "wCurEnemyLevel" if "wCurEnemyLevel" in S_ else "wCurEnemyLVL"
    g = lambda n: S_[n][1]
    wram = None
    rows, bad = [], 0
    rng = random.Random(seed0)
    global BASE
    T = open(table, "rb").read()
    nsp, osp = T[10] | T[11] << 8, T[16] | T[17] << 8
    BASE = {T[osp + 28 * i]: list(T[osp + 28 * i + 4:osp + 28 * i + 10]) for i in range(nsp)}
    for k in range(cases):
        lead = k % 13
        lvl = [100, 150, 200, 250, 255][k % 5]
        cpu = MBC(R, S_)
        poison(cpu, rng)
        # fresh, zeroed battle state where the retail party build expects it
        cpu.wr(g(LVL), lvl)
        cpu.wr(g("wIsInBattle"), 2)
        cpu.wr(g("wLinkState"), 0)
        steps, cyc = cpu.call(b, live, {"e": lead, "d": 0})
        carry = cpu.f & 0x10
        # request the hook built (wUncLGReq: after the generator RAM)
        lgw = S_["__UNC_LG_WRAM"][1] if "__UNC_LG_WRAM" in S_ else None
        req = bytes(cpu.rd(REQ + i) for i in range(36))
        n, out = lgrun(table, req)
        th = GEN1_THEMES[lead]
        exp_req_head = bytes([0, th[0], th[1], 6, 1, lvl, 0, 0])
        cnt = cpu.rd(g("wEnemyPartyCount"))
        diffs = []
        if req[:8] != exp_req_head:
            diffs.append("request head %s" % req[:8].hex())
        if not carry:
            diffs.append("no carry")
        if cnt != n:
            diffs.append("count %d != %d" % (cnt, n))
        mon1 = g("wEnemyMon1")
        for i in range(min(cnt, n)):
            m = out[i * 40:(i + 1) * 40]
            p = bytes(cpu.rd(mon1 + 44 * i + j) for j in range(44))
            disg = m[23] & 1
            exp = {"species": m[0], "type1": m[4], "type2": m[5], "catch(base)": m[2] if disg else 0,
                   "moves": [m[6], m[8], m[10], m[12]], "level": lvl, "dvs": [255, 255], "statexp": [255] * 10}
            got = {"species": p[0], "type1": p[5], "type2": p[6], "catch(base)": p[7], "moves": list(p[8:12]),
                   "level": p[33], "dvs": list(p[27:29]), "statexp": list(p[17:27])}
            if exp != got:
                diffs.append("member %d %s != %s" % (i, got, exp))
            stats = [p[34 + 2 * j] << 8 | p[35 + 2 * j] for j in range(5)]
            hp = p[1] << 8 | p[2]
            if hp != stats[0]:
                diffs.append("member %d hp not full" % i)
            bsp = m[2] if disg else m[0]
            bs = BASE[bsp]
            fs = [gen1_calc(bs[0], lvl, True)] + [gen1_calc(x, lvl, False) for x in (bs[1], bs[2], bs[5], bs[3])]
            if stats != fs:
                diffs.append("member %d stats %s != CalcStat formula %s" % (i, stats, fs))
            if disg:
                es = [m[28 + 2 * j] | m[29 + 2 * j] << 8 for j in range(5)]
                if stats != es:
                    diffs.append("member %d disguise stats %s != generator %s" % (i, stats, es))
            # the party's own move PPs come from the game's move table: non-zero for every move
            for j in range(4):
                if p[8 + j] and not (p[29 + j] & 0x3F):
                    diffs.append("member %d move %d PP 0" % (i, j))
        bad += bool(diffs)
        rows.append({"case": k, "leader": lead, "level": lvl, "seed": req[8:12].hex(), "members": cnt,
                     "steps": steps, "t_cycles": cyc, "ok": not diffs, "diffs": diffs[:4]})
    return rows, bad


def main():
    global REQ
    mode, rom, sym, table, cases = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
    REQ = load_sym(sym)[sys.argv[6][4:]][1] if sys.argv[6].startswith("sym:") else int(sys.argv[6], 16)
    if mode == "gen1":
        rows, bad = run_gen1(rom, sym, table, cases)
    else:
        import w1_sm83_gen2 as G2
        rows, bad = G2.run(mode, rom, sym, table, cases, REQ)
    cyc = [r["t_cycles"] for r in rows]
    summ = {"rom": os.path.basename(rom), "mode": mode, "cases": len(rows), "failures": bad,
            "t_cycles_mean": sum(cyc) // max(1, len(cyc)), "t_cycles_max": max(cyc) if cyc else 0}
    for r in rows:
        if not r["ok"]:
            print(json.dumps(r))
    print(json.dumps(summ))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
