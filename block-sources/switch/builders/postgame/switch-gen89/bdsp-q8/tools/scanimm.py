"""scanimm <game> <imm,imm,...> <name-regex> [--all]
List instructions using one of the immediates inside IL2CPP methods whose name matches the regex.
Function bounds: next method address in script.json."""
import sys, re, json, bisect, capstone
B = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8'
game = sys.argv[1]
imms = [int(x, 0) for x in sys.argv[2].split(',')]
rx = re.compile(sys.argv[3])
img = open(f'{B}/nso/{game}.bin', 'rb').read()
meths = json.load(open(f'{B}/il2cpp/{game}/script.json'))['ScriptMethod']
addrs = sorted({m['Address'] for m in meths})
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
pat = re.compile(r'#(0x[0-9a-f]+|\d+)\b')
seen = set()
for m in meths:
    a = m['Address']
    if a in seen or not rx.search(m['Name']): continue
    seen.add(a)
    i = bisect.bisect_right(addrs, a)
    end = addrs[i] if i < len(addrs) else a + 0x400
    end = min(end, a + 0x20000)
    for ins in md.disasm(img[a:end], a):
        for v in pat.findall(ins.op_str):
            if int(v, 0) in imms and ins.mnemonic in ('cmp', 'mov', 'movz', 'subs', 'sub', 'add', 'csel', 'cmn', 'adds', 'orr'):
                print('%08x %-45s %s %s' % (ins.address, m['Name'][:45], ins.mnemonic, ins.op_str))
