#!/usr/bin/env python3
"""UNTESTED DRAFT (lane K2). Host-side check of the PIECES FlagGet wrapper with unicorn (no game run): the built
all-blocks ROM is mapped at 0x08000000 with an empty save block; the hack's own FlagSet sets flags, the hooked
FlagGet is called, and the K2 legend rule is checked for every pair:
  before the Champion a set done flag reads set; after FLAG_SYS_GAME_CLEAR it reads clear when its battled flag is
  set and set when not; a clear flag reads clear; an unrelated set flag reads set."""
import json
import sys

import unicorn as U
from unicorn import arm_const as A

sys.path.insert(0, __import__("os").path.dirname(__file__))
import hackdata as H  # noqa: E402

GBA = 0x08000000
STOP = 0x03000100


def emu(rom, ptr_addr):
    mu = U.Uc(U.UC_ARCH_ARM, U.UC_MODE_THUMB)
    mu.mem_map(GBA, 0x2000000)
    mu.mem_write(GBA, rom)
    mu.mem_map(0x02000000, 0x40000)
    mu.mem_map(0x03000000, 0x8000)
    mu.mem_write(ptr_addr, (0x02010000).to_bytes(4, "little"))     # gSaveBlock1Ptr -> zeroed EWRAM
    return mu


def call(mu, fn, a0):
    mu.reg_write(A.UC_ARM_REG_R0, a0)
    mu.reg_write(A.UC_ARM_REG_SP, 0x03007E00)
    mu.reg_write(A.UC_ARM_REG_LR, STOP | 1)
    mu.emu_start(fn | 1, STOP, count=200000)
    return mu.reg_read(A.UC_ARM_REG_R0) & 0xFF


def main(key, rom_path, report):
    hd = H.HackData(key)
    rom = open(rom_path, "rb").read()
    rep = json.load(open(report))
    pairs = [tuple(int(x, 16) for x in p.split("<-")) for p in rep["blocks_detail"]["PIECES"]["info"]["legend_pairs"]]
    fg, fs, sb = hd.sym("FlagGet"), hd.sym("FlagSet"), hd.sym("gSaveBlock1Ptr")
    clear = hd.c["flags"]["FLAG_SYS_GAME_CLEAR"]
    out, ok = [], True
    for f, r in pairs:
        for champ in (0, 1):
            for battled in ((1,) if r == f else (0, 1)):
                mu = emu(rom, sb)
                call(mu, fs, f)
                if r != f and battled:
                    call(mu, fs, r)
                if champ:
                    call(mu, fs, clear)
                got = call(mu, fg, f)
                want = 0 if (champ and battled) else 1
                ok &= got == want
                out.append({"flag": "0x%X" % f, "battled_flag": "0x%X" % r, "champion": champ, "battled": battled,
                            "FlagGet": got, "want": want})
        mu = emu(rom, sb)
        call(mu, fs, clear)
        ok &= call(mu, fg, f) == 0               # never set -> clear, as native
    mu = emu(rom, sb)
    call(mu, fs, clear)
    call(mu, fs, 0x20F)                          # unrelated flag
    ok &= call(mu, fg, 0x20F) == 1 or 0x20F in {p[0] for p in pairs}
    ok &= call(mu, fg, clear) == 1
    return ok, out


if __name__ == "__main__":
    res = {}
    allok = True
    root = sys.argv[1]
    for key in sys.argv[2:]:
        import glob
        d = "%s/PIECES+REMATCH+FACILITY255+FACILITYHACKMONS/%s" % (root, key)
        romp = glob.glob(d + "/*[[]K2[]].gba")[0]
        ok, out = main(key, romp, d + "/x2-report.json")
        res[key] = {"pass": ok, "cases": len(out), "rows": out}
        allok &= ok
        print(key, "unicorn FlagGet rule:", "PASS" if ok else "FAIL", len(out), "cases")
    open(root + "/../uc-flagget.json", "w").write(json.dumps(res, indent=1) + "\n")
    print("UNICORN", "PASS" if allok else "FAIL")
    sys.exit(0 if allok else 1)
