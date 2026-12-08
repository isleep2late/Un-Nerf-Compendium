import sys, os, json, re
game, rom, out = sys.argv[1:4]
RP = '/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-g123/work/proofs'
DK = {'ruby': 'rs', 'sapphire': 'rs', 'emerald': 'emerald', 'firered': 'frlg', 'leafgreen': 'frlg'}[game]
os.environ['RS_GAME'] = game
sys.path.insert(0, os.path.join(RP, DK, 'emu'))
if DK == 'frlg':
    from pctest_frlg import *
else:
    from pctest import *
FOFS = {'rs': 0x1220, 'emerald': 0x1270, 'frlg': 0x0EE0}[DK]
CLEAR = {'rs': 0x804, 'emerald': 0x864, 'frlg': 0x82C}[DK]
LO, HI = 0x20, 0x800
def start():
    if DK == 'frlg':
        t = T(rom, os.path.join(RP, DK, 'emu', 'frlg-start.sav'))
        for f in range(9000):
            t.e.run(1, 0 if f < 200 else (A if (f // 10) % 2 == 0 else 0))
            if f > 600 and t.e.u32(RAM['gMain'] + 4) == CB2_OVERWORLD and t.e.u8(SCRIPT_STATUS) == 2:
                t.e.run(60, 0); break
    elif DK == 'emerald':
        t = T(rom, os.path.join(RP, DK, 'emu', 'emerald.sav'), os.path.join(RP, DK, 'emu', 'emerald-r101-setup.state'))
    else:
        t = T(rom, os.path.join(RP, DK, 'emu', game + '.sav'), os.path.join(RP, DK, 'emu', game + '-ow.state'))
    t.outside()
    return t
def flags(t):
    return bytearray(t.e.rd(sb1(t.e) + FOFS, 0x120))
def setflag(t, i, v):
    b = flags(t)
    b[i // 8] = (b[i // 8] | (1 << (i % 8))) if v else (b[i // 8] & ~(1 << (i % 8)))
    t.e.wr(sb1(t.e) + FOFS, bytes(b))
def run(clear):
    t = start()
    b = flags(t)
    for i in range(LO, HI):
        b[i // 8] |= 1 << (i % 8)
    t.e.wr(sb1(t.e) + FOFS, bytes(b))
    setflag(t, CLEAR, clear)
    w = t.outside()
    a = flags(t)
    gone = [i for i in range(LO, HI) if not (a[i // 8] >> (i % 8)) & 1]
    return w, gone
wb, before = run(0)
wa, after = run(1)
regen = sorted(set(after) - set(before))
res = dict(game=game, rom=rom, warp_frames=[wb, wa], cleared_before=[hex(i) for i in before], cleared_after_only=[hex(i) for i in regen], count=len(regen))
json.dump(res, open(out, 'w'), indent=1)
print(game, 'warps', wb, wa, 'cleared before the Champion:', len(before), 'extra cleared after:', len(regen))
