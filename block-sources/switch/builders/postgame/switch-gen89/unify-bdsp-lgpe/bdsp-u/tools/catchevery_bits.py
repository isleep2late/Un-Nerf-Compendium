import sys, os
ADD = {'BrilliantDiamond': [144, 145, 146, 249], 'ShiningPearl': [243, 244, 245, 250]}
TAB = 88


def main(repo):
    for g, sp in ADD.items():
        p = os.path.join(repo, 'bdsp', g, 'exefs', 'catchevery.pchtxt')
        L = open(p).read().split('\n')
        i = [k for k, l in enumerate(L) if l.startswith('02CF6E00 ')]
        assert len(i) == 1, p
        a, h = L[i[0]].split()
        b = bytearray(bytes.fromhex(h))
        assert len(b) == 156
        n0 = sum(bin(x).count('1') for x in b[TAB:TAB + 64])
        assert n0 in (30, 32) or all(b[TAB + s // 8] >> (s % 8) & 1 for s in sp), (g, n0)
        for s in sp: b[TAB + s // 8] |= 1 << (s % 8)
        L[i[0]] = a + ' ' + b.hex().upper()
        open(p, 'w').write('\n'.join(L))
        print(g, n0, '->', sum(bin(x).count('1') for x in b[TAB:TAB + 64]))


if __name__ == '__main__':
    main(sys.argv[1])
