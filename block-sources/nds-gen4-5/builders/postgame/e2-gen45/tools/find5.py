import sys, struct, re, glob
PATS = {'opp': rb'\x30\x1c\x32\x22(....)\x03\xb0\xf0\xbd', 'ply': rb'\x32\x1c\x32\x23\x32\x24(....)',
        'ev': rb'(.)\x48(....)\xff\x28\x00\xdd\xff\x20'}
for f in sorted(glob.glob('dump/%s-ov*.bin' % sys.argv[1])):
    b = open(f, 'rb').read()
    for k, p in PATS.items():
        for m in re.finditer(p, b, re.S):
            if m.start() % 2: continue
            print(f, k, hex(m.start()))
