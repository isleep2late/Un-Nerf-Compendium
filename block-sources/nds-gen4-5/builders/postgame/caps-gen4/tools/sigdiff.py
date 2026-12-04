import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ndscode import *


def runs(a, b, gap=4):
    out = []
    n = min(len(a), len(b))
    i = 0
    while i < n:
        if a[i] != b[i]:
            j = i
            k = i
            while k < n and k - j <= gap:
                if a[k] != b[k]:
                    j = k
                k += 1
            out.append((i, j + 1))
            i = j + 1
        else:
            i += 1
    if len(a) != len(b):
        out.append((n, max(len(a), len(b))))
    return out


def regions(d):
    r = {'arm9': load_arm9(d)}
    for o in overlays(d):
        r['ov%d' % o[0]] = load_overlay(d, o[0])
    return r


def diff(ra, rb, files=()):
    rows = []
    A, B = open(ra, 'rb').read(), open(rb, 'rb').read()
    ga, gb = regions(A), regions(B)
    for k in ga:
        a, b = ga[k], gb[k]
        for s, e in runs(a['data'], b['data']):
            row = {'region': k, 'ram': a['ram'] + s, 'data_off': s, 'retail': bytes(a['data'][s:e]).hex(), 'patched': bytes(b['data'][s:e]).hex(),
                   'compressed': a['compressed']}
            if not a['compressed']:
                row['rom_off'] = a['off'] + s
            rows.append(row)
    for p in files:
        fa, fb = file_id(A, p), file_id(B, p)
        sa, ea = file_range(A, fa)
        sb, eb = file_range(B, fb)
        rows.append({'region': 'file:' + p, 'rom_off_retail': sa, 'size_retail': ea - sa, 'rom_off_patched': sb, 'size_patched': eb - sb,
                     'retail_sha1': sha1(A[sa:ea]), 'patched_sha1': sha1(B[sb:eb])})
    return rows


if __name__ == '__main__':
    rows = diff(sys.argv[1], sys.argv[2], sys.argv[3:])
    for r in rows:
        print(json.dumps(r))
