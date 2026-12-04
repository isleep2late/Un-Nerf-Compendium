"""UNTESTED DRAFT. Lane X3: expansion 1.15 script readers. The 1.15 trainerbattle is one fixed 41-byte command
(asm/macros/event.inc, expansion/1.15.2, identical in Heart & Soul 2.0.6's own source): 5C flags(mode<<4|bits)
localIdA opponentA introA defeatA retA localIdB opponentB introB defeatB retB victory cannotBattle rivalFlags."""
import re
import struct

GBA = 0x08000000
TB_LEN = 41
MODES = {0: "single", 1: "continue_no_music", 2: "continue", 3: "no_intro", 4: "double", 5: "rematch",
         6: "continue_double", 7: "rematch_double", 8: "continue_double_no_music", 13: "two_trainers", 14: "early_rival"}


def okp(rom, p):
    return p == 0 or GBA <= p < GBA + len(rom)


def trainerbattles(rom, maxtid=4000):
    out = []
    for m in re.finditer(rb"\x5c", rom):
        off = m.start()
        if off + TB_LEN > len(rom):
            break
        fl = rom[off + 1]
        mode = fl >> 4
        if mode not in MODES:
            continue
        tid = struct.unpack_from("<H", rom, off + 3)[0]
        tidb = struct.unpack_from("<H", rom, off + 18)[0]
        if not 0 < tid <= maxtid or tidb > maxtid:
            continue
        pa = struct.unpack_from("<3I", rom, off + 5)
        pb = struct.unpack_from("<3I", rom, off + 20)
        pv = struct.unpack_from("<2I", rom, off + 32)
        if not all(okp(rom, p) for p in pa + pb + pv):
            continue
        if pa[1] == 0:            # every battle has a defeat text
            continue
        if mode in (1, 2, 6, 8) and pa[2] == 0:
            continue
        if mode in (0, 3, 5) and (tidb or any(pb)):
            continue
        out.append({"off": off, "type": mode, "flags": fl, "tid": tid, "tidb": tidb, "len": TB_LEN,
                    "intro": pa[0], "defeat": pa[1], "ret": pa[2], "local": rom[off + 2]})
    return out


def event_ptr(tb):
    """script run after the battle is won: CONTINUE_SCRIPT modes use retAddrA; the others continue after the command"""
    if tb["type"] in (1, 2, 6, 8) and tb["ret"]:
        return tb["ret"]
    return GBA + tb["off"] + TB_LEN


def no_intro(tid, defeat):
    """trainerbattle_no_intro in the 1.15 format (flags: mode 3, playMusicA)"""
    return (b"\x5c" + bytes([(3 << 4) | 4, 0]) + struct.pack("<H", tid) + struct.pack("<III", 0, defeat, 0) +
            b"\x00" + struct.pack("<H", 0) + struct.pack("<IIIII", 0, 0, 0, 0, 0) + b"\x00")


assert len(no_intro(1, GBA)) == TB_LEN
