import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import discover as D

OPS3 = {0x01: "ld bc,", 0x11: "ld de,", 0x21: "ld hl,", 0xFA: "ld a,[]", 0xEA: "ld [],a", 0xC3: "jp", 0xCD: "call"}

def cb(b):
    kind = ("rot", "bit", "res", "set")[b >> 6]
    reg = ("b", "c", "d", "e", "h", "l", "[hl]", "a")[b & 7]
    return "%s %d,%s" % (kind, (b >> 3) & 7, reg) if b >= 0x40 else "rot/shift %s" % reg

L3 = {0x01, 0x11, 0x21, 0x31, 0x08, 0xC2, 0xC3, 0xC4, 0xCA, 0xCC, 0xCD, 0xD2, 0xD4, 0xDA, 0xDC, 0xEA, 0xFA}
L2 = {0x06, 0x0E, 0x16, 0x1E, 0x26, 0x2E, 0x36, 0x3E, 0x18, 0x20, 0x28, 0x30, 0x38, 0xC6, 0xCE, 0xD6, 0xDE, 0xE6, 0xEE, 0xF6, 0xFE, 0xE0, 0xF0, 0xE8, 0xF8, 0xCB, 0x10}
HL_CHANGED = {0x21, 0x23, 0x2B, 0x2A, 0x22, 0x32, 0x3A, 0x09, 0x19, 0x29, 0x39, 0xE1, 0x26, 0x2E, 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x67, 0x68, 0x69, 0x6A, 0x6B, 0x6C, 0x6D, 0x6F, 0x66, 0x6E, 0xF8, 0xCD, 0xC4, 0xCC, 0xD4, 0xDC}

def sweep(rom, o):
    ops = []
    for _ in range(64):
        b = rom[o]
        if b in HL_CHANGED or b in (0xC9, 0xC3, 0xE9):
            break
        if b == 0xCB and rom[o + 1] & 7 == 6:
            ops.append(cb(rom[o + 1]))
        o += 3 if b in L3 else 2 if b in L2 else 1
    return ops

def scan(path):
    rom = open(path, "rb").read()
    A = D.discover(path)
    ev = A["ev_byte"]
    out = {"event_byte": ev, "refs": {}}
    for addr in (ev, ev + 1):
        pat = bytes([addr & 0xFF, addr >> 8])
        refs = []
        i = rom.find(pat)
        while i >= 0:
            op = OPS3.get(rom[i - 1], "data")
            nxt = rom[i + 2:i + 6]
            follow = ""
            if op == "ld hl,":
                follow = "; ".join(sweep(rom, i + 2))
            elif op == "ld a,[]":
                follow = cb(nxt[1]) if nxt[0] == 0xCB else "%02x %02x" % (nxt[0], nxt[1])
            refs.append({"offset": i - 1, "before": op, "then": follow, "bytes": rom[i - 1:i + 6].hex()})
            i = rom.find(pat, i + 1)
        out["refs"]["%04x" % addr] = refs
    return out

if __name__ == "__main__":
    for p in sys.argv[1:]:
        R = scan(p)
        print(os.path.basename(p), "event byte %04x" % R["event_byte"])
        for a, refs in R["refs"].items():
            print("  every place the two bytes of address %s occur in the ROM: %d" % (a, len(refs)))
            for r in refs:
                print("    %05x %-8s %-34s %s" % (r["offset"], r["before"], r["then"], r["bytes"]))
