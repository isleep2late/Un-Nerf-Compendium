import dpscript as D, scan
M = D.maps()
users = {}
for m in M:
    users.setdefault(m['scr'], []).append(m['name'])
for n, b, offs in scan.allscripts():
    d = scan.full(b, offs)
    ps = sorted(d)
    for i, p in enumerate(ps):
        c, name, args = d[p]
        if c == 0x28 and args[0] == 0x8004 and 328 <= args[1] <= 419:
            tm = args[1] - 327
            flags = []
            for q in ps[i + 1:i + 14]:
                cc, nn, aa = d[q]
                if cc in (0x1E,):
                    flags.append('set:%X' % aa[0])
                if cc == 0x14:
                    flags.append('run:%X' % aa[0])
            prev = []
            for q in ps[max(0, i - 8):i]:
                cc, nn, aa = d[q]
                if cc == 0x20:
                    prev.append('chk:%X' % aa[0])
            print('TM%02d' % tm, n, ','.join(users.get(n, ['common'])[:3]), '%X' % p, ' '.join(flags), ' '.join(prev), sep='\t')
