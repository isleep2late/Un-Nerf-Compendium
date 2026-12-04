import sys, os, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ndscode import *

PT_SITES = [
    ('LEVEL255', 'exp-cap-1', 'arm9', 0x0207560C, 2),
    ('LEVEL255', 'exp-cap-2', 'arm9', 0x0207561C, 2),
    ('LEVEL255', 'levelup-max', 'arm9', 0x02076B4A, 2),
    ('LEVEL255', 'levelup-next', 'arm9', 0x02076B68, 4),
    ('LEVEL255', 'candy-check', 'arm9', 0x02096346, 2),
    ('LEVEL255', 'candy-apply', 'arm9', 0x02096892, 2),
    ('LEVEL255', 'summary-info', 'arm9', 0x0209053C, 2),
    ('LEVEL255', 'summary-data', 'arm9', 0x0208D17A, 2),
    ('LEVEL255', 'summary-bar', 'arm9', 0x0208D86A, 2),
    ('LEVEL255', 'battle-exp', 'ov16', 0x02248DE8, 2),
    ('LEVEL255', 'healthbox-bar', 'ov16', 0x02267E42, 2),
    ('LEVEL255', 'bparty-init', 'ov13', 0x02220EFE, 2),
    ('LEVEL255', 'bparty-bar', 'ov13', 0x022212DA, 2),
    ('LEVEL255', 'bparty-text', 'ov13', 0x02222172, 2),
    ('LEVEL255', 'daycare', 'ov5', 0x021E6270, 2),
    ('LEVEL255', 'poketch-dc', 'ov40', 0x02256740, 6),
    ('LEVEL255', 'growth-a', 'arm9', 0x02075AE4, 0x54),
    ('LEVEL255', 'growth-b', 'arm9', 0x02075B9C, 0x30),
    ('EVTOTAL', 'vitamin-check', 'arm9', 0x02096710, 4),
    ('EVTOTAL', 'vitamin-apply', 'arm9', 0x02096F18, 4),
    ('EVTOTAL', 'battle-evs', 'ov16', 0x0224995C, 4),
]


def mask_of(b):
    m = [True] * len(b)
    i = 0
    while i + 1 < len(b):
        h = b[i] | (b[i + 1] << 8)
        if 0xF000 <= h < 0xF800 and i + 3 < len(b):
            h2 = b[i + 2] | (b[i + 3] << 8)
            if h2 >= 0xF800 or 0xE800 <= h2 < 0xF000:
                m[i] = m[i + 1] = m[i + 2] = m[i + 3] = False
                i += 4
                continue
        if 0x48 <= b[i + 1] <= 0x4F:
            m[i] = False
        if 0xD0 <= b[i + 1] <= 0xDD or 0xE0 <= b[i + 1] <= 0xE7:
            m[i] = False
        i += 2
    return m


def search(hay, pat, m):
    res = []
    first = next(k for k in range(len(pat)) if m[k])
    start = 0
    while True:
        j = hay.find(pat[first:first + 1], start)
        if j < 0:
            break
        s = j - first
        if s >= 0 and s + len(pat) <= len(hay) and s % 2 == 0:
            if all((not m[k]) or hay[s + k] == pat[k] for k in range(len(pat))):
                res.append(s)
        start = j + 1
    return res


def regions(d):
    r = [load_arm9(d)]
    for o in overlays(d):
        r.append(load_overlay(d, o[0]))
    return r


def main():
    pt = open(sys.argv[1], 'rb').read()
    tgt = open(sys.argv[2], 'rb').read()
    pr = {x['reg']: x for x in regions(pt)}
    tr = regions(tgt)
    out = []
    for blk, sid, reg, addr, n in PT_SITES:
        src = pr[reg]
        o = addr - src['ram']
        found = None
        for w in (24, 16, 12, 8, 6, 4):
            pat = bytes(src['data'][o - w:o + n + w])
            m = mask_of(pat)
            hits = []
            for t in tr:
                for s in search(bytes(t['data']), pat, m):
                    hits.append((t['reg'], t['ram'] + s + w))
            if len(hits) == 1:
                found = (hits[0], w)
                break
            if len(hits) > 1:
                found = ('many', w, hits[:6])
                break
        print(sid, reg, hex(addr), '->', found if found and found[0] == 'many' else (found and (found[0][0], hex(found[0][1]), 'w=%d' % found[1])))
        if found and found[0] != 'many':
            t = next(x for x in tr if x['reg'] == found[0][0])
            to = found[0][1] - t['ram']
            out.append({'block': blk, 'id': sid, 'reg': found[0][0], 'addr': found[0][1], 'bytes': bytes(t['data'][to:to + n]).hex(), 'pt': bytes(src['data'][o:o + n]).hex()})
    json.dump(out, open(sys.argv[3], 'w'), indent=1)


main()
