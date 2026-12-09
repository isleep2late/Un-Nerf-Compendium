import sys, csv, struct
pkl, tsv, lang, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
version = int(sys.argv[6]) if len(sys.argv) > 6 else 0
d = open(pkl, 'rb').read()
count = len(d) // 0xCD
cards = [d[i * 0xCC:(i + 1) * 0xCC] for i in range(count)]
tail = d[count * 0xCC:count * 0xCC + count]
real = set(struct.unpack_from('<H', c, 0xB0)[0] for c in cards)
rows = [r for t in tsv.split(',') for r in csv.DictReader(open(t, encoding='utf-8'), delimiter='\t')]
picked, seen, used = [], set(), set()
for r in rows:
    if r['pkhex_legal'] != 'yes' or (sys.argv[5] not in r['languages'].split(',')):
        continue
    refs = sorted(int(x.strip()[8:]) for x in r['pkhex_ref'].split(';') if x.strip().startswith('pgf.pkl#'))
    for i in refs:
        c = cards[i]
        cid = struct.unpack_from('<H', c, 0xB0)[0]
        if c[0xB3] != 1 or c[0x1D] not in (0, lang) or cid >= 0x800:
            continue
        if version and (tail[i] >> 4) not in (0, lang):
            continue
        if cid in seen:
            if not version or i in used:
                continue
            cid = 0x400 + i
            if cid in real or cid in seen or cid >= 0x7FE:
                continue
        seen.add(cid)
        used.add(i)
        c = bytearray(c)
        struct.pack_into('<H', c, 0xB0, cid)
        c[0xB4] &= ~0x02
        note = ''
        if version:
            restrict = (tail[i] & 0x0F) or 0x0F
            if c[0x04] == 0 and not restrict & (1 << (version - 20)):
                pair = [v for v in ((20, 21, 22, 23) if version < 22 else (22, 23, 20, 21)) if restrict & (1 << (v - 20))]
                if not pair:
                    seen.discard(cid)
                    continue
                c[0x04] = pair[0]
                note = ' origin %d' % pair[0]
        picked.append(bytes(c))
        print(r['order'], r['species'], 'id', cid, 'lang', c[0x1D], 'pgf', i, note)
        break
blob = struct.pack('<I', len(picked)) + b''.join(picked)
open(out, 'wb').write(blob)
print('cards', len(picked), 'bytes', len(blob))
