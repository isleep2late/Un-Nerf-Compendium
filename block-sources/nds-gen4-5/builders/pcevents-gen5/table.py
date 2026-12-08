import sys, csv, struct
pkl, tsv, lang, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
d = open(pkl, 'rb').read()
cards = [d[i * 0xCC:(i + 1) * 0xCC] for i in range(len(d) // 0xCC)]
rows = list(csv.DictReader(open(tsv, encoding='utf-8'), delimiter='\t'))
picked, seen = [], set()
for r in rows:
    if r['pkhex_legal'] != 'yes' or (sys.argv[5] not in r['languages'].split(',')):
        continue
    refs = sorted(int(x.strip()[8:]) for x in r['pkhex_ref'].split(';') if x.strip().startswith('pgf.pkl#'))
    for ref in ['pgf.pkl#%d' % i for i in refs]:
        c = cards[int(ref[8:])]
        cid = struct.unpack_from('<H', c, 0xB0)[0]
        if c[0xB3] != 1 or c[0x1D] not in (0, lang) or cid in seen or cid >= 0x800:
            continue
        seen.add(cid)
        c = bytearray(c)
        c[0xB4] &= ~0x02
        picked.append(bytes(c))
        print(r['order'], r['species'], 'id', cid, 'lang', c[0x1D])
blob = struct.pack('<I', len(picked)) + b''.join(picked)
open(out, 'wb').write(blob)
print('cards', len(picked), 'bytes', len(blob))
