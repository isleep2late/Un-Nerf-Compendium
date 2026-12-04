"""scancall <game> <callee hex,...> <imm,...> [window]
Find `bl callee` followed within `window` instructions by an instruction using one of the immediates.
Scans the whole .text (linear sweep, 4-byte aligned)."""
import sys, re, json, bisect, struct, capstone
B = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8'
game = sys.argv[1]
callees = {int(x, 16) for x in sys.argv[2].split(',')}
imms = {int(x, 0) for x in sys.argv[3].split(',')}
win = int(sys.argv[4]) if len(sys.argv) > 4 else 4
img = open(f'{B}/nso/{game}.bin', 'rb').read()
meths = json.load(open(f'{B}/il2cpp/{game}/script.json'))['ScriptMethod']
addrs = sorted((m['Address'], m['Name']) for m in meths)
keys = [a for a, _ in addrs]
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
pat = re.compile(r'#(0x[0-9a-f]+|\d+)\b')
text_end = 0x2cf6a30
for off in range(0, text_end, 4):
    w = struct.unpack_from('<I', img, off)[0]
    if w >> 26 != 0x25: continue
    imm = w & 0x3FFFFFF
    if imm & 0x2000000: imm -= 0x4000000
    if off + imm * 4 not in callees: continue
    for ins in md.disasm(img[off + 4: off + 4 + 4 * win], off + 4):
        if any(int(v, 0) in imms for v in pat.findall(ins.op_str)):
            i = bisect.bisect_right(keys, off) - 1
            print('%08x %-55s %s %s' % (ins.address, addrs[i][1][:55], ins.mnemonic, ins.op_str))
