import re, glob, collections
names = {}
src = {}
for f in sorted(glob.glob('swsh-mod/names/*_*.tsv')):
    if f.endswith('all.tsv'):
        continue
    for l in open(f):
        h, s, n, _ = l.rstrip('\n').split('\t')
        names[int(s)] = n
        src[int(s)] = f.split('/')[-1]
used = collections.Counter()
unknown = collections.Counter()
refs = collections.defaultdict(set)
for p in glob.glob('swsh-amx/disasm/*.pasm'):
    t = open(p).read().split('\n')
    for i, l in enumerate(t):
        m = re.search(r'SYSREQ_N (FlagGet|FlagSet|FlagReset|WorkGet|WorkSet|VanishFlagGet|WorkAdd)\b', l)
        if m:
            mm = re.findall(r'(-?\d{6,})', t[i - 1])
            for x in mm:
                x = int(x)
                refs[x].add(p.split('/')[-1][:-5])
                if x in names:
                    used[x] += 1
                else:
                    unknown[x] += 1
print('known used', len(used), 'unknown', len(unknown))
allrefs = set()
for p in glob.glob('swsh-amx/disasm/*.pasm'):
    allrefs |= set(int(x) for x in re.findall(r'(-?\d{12,})', open(p).read()))
unused = [(src[h], names[h]) for h in names if h not in allrefs]
print('table names never referenced:', len(unused))
for s, n in sorted(unused):
    print(s, n)
