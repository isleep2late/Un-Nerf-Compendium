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
        if c in (0x124, 0x2BD, 0x21C):
            after = []
            for q in ps[i + 1:i + 16]:
                cc, nn, aa = d[q]
                if cc in (0x1E, 0x1F, 0x28):
                    after.append('%s:%s' % ({0x1E: 'set', 0x1F: 'clr', 0x28: 'var'}[cc], ','.join('%X' % a for a in aa)))
            print(n, ','.join(users.get(n, ['common'])[:2]), '%X' % p, name.replace('ScrCmd_', ''), ['%X' % a for a in args], ' '.join(after), sep='\t')
