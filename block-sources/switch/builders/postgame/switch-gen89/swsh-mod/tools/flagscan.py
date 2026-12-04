import re, glob, sys
names = {}
for f in sorted(glob.glob('swsh-mod/names/*_*.tsv')):
    if f.endswith('all.tsv'):
        continue
    for l in open(f):
        h, s, n, _ = l.rstrip('\n').split('\t')
        names[int(s)] = n
open('swsh-mod/names/all.tsv', 'w').write(''.join(f'{k}\t{v}\n' for k, v in names.items()))
for fn in sys.argv[1:]:
    t = open(f'swsh-amx/disasm/{fn}.pasm').read().split('\n')
    print('==', fn)
    for i, l in enumerate(t):
        m = re.search(r'SYSREQ_N (Flag\w+|Work\w+|PokePartyAddMember|Vanish\w*|RomGetVersion)', l)
        if m:
            prev = t[i - 1]
            mm = re.findall(r'-?\d{6,}', prev)
            print(' ', l.split('//')[1].strip(), m.group(1), [names.get(int(x), x) for x in mm])
