import os, re
W = '/path/to/AI/is2l-cloud/unc-gbjp/work/spaceworld'
P = W + '/postgame'
pairs = [
    ('jp/pokegold-spaceworld-debug-correctheader', '../jp-save/pokegold-spaceworld-debug-correctheader'),
    ('jp/pokesilver-spaceworld-debug-correctheader', '../jp-save/pokesilver-spaceworld-debug-correctheader'),
    ('jp/pokegold-spaceworld-correctheader', '../jp-save/pokegold-spaceworld-correctheader'),
    ('jp/pokesilver-spaceworld-correctheader', '../jp-save/pokesilver-spaceworld-correctheader'),
    ('en/pokegold-spaceworld-correctheader', '../en-save/pokegold-spaceworld-correctheader'),
]
def sym(path):
    m = {}
    for l in open(path, encoding='utf-8', errors='replace'):
        l = l.split(';')[0].strip()
        if ':' in l and ' ' in l:
            a, n = l.split(' ', 1)
            b, x = a.split(':')
            m[n] = int(b, 16) * 0x4000 + int(x, 16) - (0x4000 if int(b, 16) else 0)
    return m
bad = 0
for new, old in pairs:
    a = open(os.path.join(P, old + '.gb'), 'rb').read()
    b = open(os.path.join(P, new + '.gb'), 'rb').read()
    s = sym(os.path.join(P, new + '.sym'))
    ranges = []
    i = 0
    while i < len(a):
        if a[i] != b[i]:
            j = i
            while j < len(a) and (a[j] != b[j] or (j + 4 < len(a) and a[j+1:j+5] != b[j+1:j+5])):
                j += 1
            ranges.append((i, j))
            i = j
        i += 1
    print('==', new, 'changed bytes', sum(1 for x, y in zip(a, b) if x != y), 'ranges', len(ranges))
    for x, y in ranges:
        print('   %02x:%04x-%04x' % (x // 0x4000, (x % 0x4000) + (0x4000 if x >= 0x4000 else 0), ((y - 1) % 0x4000) + (0x4000 if y - 1 >= 0x4000 else 0)), y - x)
    sh = s.get('SilentHill_Blocks')
    if sh is None or b[sh + 39] != 0x01 or a[sh + 39] != 0x6b:
        print('ASSERT FAIL silent hill block'); bad += 1
    ev = s.get('EvosAttacks')
    lock = s.get('Route23_ScriptLoader', s.get('RouteSilentEast_ScriptLoader'))
    if lock is None or b[lock:lock + 3] != bytes([0xfa, 0x5a, 0xd6]) or b[lock + 12] != 0xc3:
        print('ASSERT FAIL lock routine'); bad += 1
    jl = s.get('CheckLabDoor.jump')
    if jl is not None and lock is not None and b[lock + 13] | (b[lock + 14] << 8) != (jl % 0x4000) + 0x4000:
        print('ASSERT FAIL lock jump target'); bad += 1
    if lock is not None and lock // 0x4000 != 0x36:
        print('ASSERT FAIL lock bank'); bad += 1
    sso = s.get('SetSendOutAnimParam')
    if sso is None or sso // 0x4000 != 0x0f:
        print('ASSERT FAIL send out bank'); bad += 1
    for site in (0xf * 0x4000 + 0x0fe9, 0xf * 0x4000 + 0x1359):
        if b[site] != 0xcd or b[site + 1] | (b[site + 2] << 8) != (sso % 0x4000) + 0x4000 or b[site + 3:site + 5] != bytes([0x18, 20]):
            print('ASSERT FAIL send out site %x' % site); bad += 1
    if b'\x04\x01\x00' not in b[ev:ev + 0x1700] if ev else True:
        print('ASSERT FAIL trade entries'); bad += 1
print('ASSERTS', 'FAILED %d' % bad if bad else 'OK')
