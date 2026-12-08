import dpscript as D, sys, os, struct
M = D.maps()
mapof = {}
for m in M:
    mapof.setdefault(m['scr'], []).append(m['name'])
ini = set(m['ini'] for m in M)


def allscripts(root=D.ROOT):
    for n in range(1051):
        if n in ini:
            continue
        b = open(D.scr_path(n, root), 'rb').read()
        try:
            offs, _ = D.script_offsets(b)
        except Exception:
            continue
        if not offs or any(o < 0 or o >= len(b) for o in offs):
            continue
        yield n, b, offs


def full(b, offs):
    d = {}
    for o in offs:
        try:
            d.update(D.disasm(b, o))
        except Exception:
            pass
    return d


if __name__ == '__main__':
    want = set(int(x, 0) for x in sys.argv[1:])
    for n, b, offs in allscripts():
        d = full(b, offs)
        for p in sorted(d):
            c, name, args = d[p]
            if any((not isinstance(a, tuple)) and a in want for a in args):
                print(n, mapof.get(n, ['?'])[0], '%X' % p, name, [hex(a) if not isinstance(a, tuple) else 'L%X' % a[1] for a in args])
