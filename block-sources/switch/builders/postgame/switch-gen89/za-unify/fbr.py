import struct, sys, json

SC = {1: ('B', 1), 2: ('B', 1), 3: ('b', 1), 4: ('B', 1), 5: ('h', 2), 6: ('H', 2), 7: ('i', 4), 8: ('I', 4), 9: ('q', 8), 10: ('Q', 8), 11: ('f', 4), 12: ('d', 8)}


class T:
    def __init__(s, b, p):
        s.b = b
        s.p = p
        s.vt = p - struct.unpack_from('<i', b, p)[0]
        s.vs = struct.unpack_from('<H', b, s.vt)[0]

    def off(s, i):
        o = 4 + 2 * i
        if o >= s.vs:
            return 0
        v = struct.unpack_from('<H', s.b, s.vt + o)[0]
        return s.p + v if v else 0

    def sc(s, i, f, d=0):
        o = s.off(i)
        return struct.unpack_from('<' + f, s.b, o)[0] if o else d

    def ind(s, i):
        o = s.off(i)
        return o + struct.unpack_from('<I', s.b, o)[0] if o else 0

    def st(s, i):
        o = s.ind(i)
        if not o:
            return None
        n = struct.unpack_from('<I', s.b, o)[0]
        return s.b[o + 4:o + 4 + n].decode('utf8', 'replace')

    def tab(s, i):
        o = s.ind(i)
        return T(s.b, o) if o else None

    def vec(s, i):
        o = s.ind(i)
        if not o:
            return []
        n = struct.unpack_from('<I', s.b, o)[0]
        return [T(s.b, o + 4 + 4 * k + struct.unpack_from('<I', s.b, o + 4 + 4 * k)[0]) for k in range(n)]


class Schema:
    def __init__(s, bfbs):
        r = T(bfbs, struct.unpack_from('<I', bfbs, 0)[0])
        s.objects = []
        for o in r.vec(0):
            fs = []
            for f in o.vec(1):
                t = f.tab(1)
                fs.append({'name': f.st(0), 'base': t.sc(0, 'b'), 'elem': t.sc(1, 'b'), 'index': t.sc(2, 'i', -1), 'id': f.sc(2, 'H'), 'offset': f.sc(3, 'H'), 'di': f.sc(4, 'q'), 'dr': f.sc(5, 'd', 0.0)})
            fs.sort(key=lambda x: x['id'])
            s.objects.append({'name': o.st(0), 'fields': fs, 'struct': bool(o.sc(2, 'B')), 'align': o.sc(3, 'i', 1), 'size': o.sc(4, 'i')})
        s.enums = []
        for e in r.vec(1):
            s.enums.append({'name': e.st(0), 'vals': {v.sc(1, 'q'): v.st(0) for v in e.vec(1)}, 'union': bool(e.sc(2, 'B'))})
        rt = r.tab(4)
        s.root = rt.st(0)
        s.byname = {o['name']: k for k, o in enumerate(s.objects)}

    def decode(s, b, pos=False):
        s.pos = pos
        s.strpos = {}
        return s._table(b, struct.unpack_from('<I', b, 0)[0], s.byname[s.root])

    def _scalar(s, b, o, f):
        fmt, _ = SC[f['base'] if f['base'] != 14 else f['elem']]
        v = struct.unpack_from('<' + fmt, b, o)[0]
        return v

    def _struct(s, b, o, oi):
        ob = s.objects[oi]
        d = {}
        for f in ob['fields']:
            if f['base'] in SC:
                d[f['name']] = struct.unpack_from('<' + SC[f['base']][0], b, o + f['offset'])[0]
                if s.pos:
                    d['@' + f['name']] = o + f['offset']
            elif f['base'] == 15:
                d[f['name']] = s._struct(b, o + f['offset'], f['index'])
        return d

    def _table(s, b, p, oi):
        ob = s.objects[oi]
        t = T(b, p)
        d = {}
        if s.pos:
            d['@'] = p
        for f in ob['fields']:
            o = t.off(f['id'])
            bt = f['base']
            if bt in SC:
                if o:
                    d[f['name']] = struct.unpack_from('<' + SC[bt][0], b, o)[0]
                    if s.pos:
                        d['@' + f['name']] = o
                else:
                    d[f['name']] = f['dr'] if bt in (11, 12) else f['di']
                    if s.pos:
                        d['@' + f['name']] = None
            elif not o:
                d[f['name']] = None
            elif bt == 13:
                q = o + struct.unpack_from('<I', b, o)[0]
                n = struct.unpack_from('<I', b, q)[0]
                d[f['name']] = b[q + 4:q + 4 + n].decode('utf8', 'replace')
                s.strpos.setdefault(d[f['name']], q)
            elif bt == 15:
                if s.objects[f['index']]['struct']:
                    d[f['name']] = s._struct(b, o, f['index'])
                else:
                    d[f['name']] = s._table(b, o + struct.unpack_from('<I', b, o)[0], f['index'])
            elif bt == 14:
                q = o + struct.unpack_from('<I', b, o)[0]
                n = struct.unpack_from('<I', b, q)[0]
                et = f['elem']
                out = []
                if et in SC:
                    fmt, sz = SC[et]
                    out = list(struct.unpack_from('<%d%s' % (n, fmt), b, q + 4))
                    if s.pos:
                        d['@' + f['name']] = q + 4
                elif et == 13:
                    for k in range(n):
                        e = q + 4 + 4 * k
                        e += struct.unpack_from('<I', b, e)[0]
                        m = struct.unpack_from('<I', b, e)[0]
                        out.append(b[e + 4:e + 4 + m].decode('utf8', 'replace'))
                elif et == 15:
                    eo = s.objects[f['index']]
                    for k in range(n):
                        if eo['struct']:
                            out.append(s._struct(b, q + 4 + eo['size'] * k, f['index']))
                        else:
                            e = q + 4 + 4 * k
                            out.append(s._table(b, e + struct.unpack_from('<I', b, e)[0], f['index']))
                d[f['name']] = out
            else:
                d[f['name']] = '?%d' % bt
        return d


def strip(x):
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items() if not k.startswith('@')}
    if isinstance(x, list):
        return [strip(v) for v in x]
    return x


class Enc:
    def __init__(s, sc):
        s.sc = sc
        s.b = bytearray(4)
        s.vts = {}
        s.pend = []
        s.fix = []
        s.oldstr = {}

    def pad(s, a, bias=0):
        while (len(s.b) + bias) % a:
            s.b.append(0)

    def setoff(s, at, target):
        struct.pack_into('<I', s.b, at, target - at)

    def string(s, t):
        e = t.encode('utf8')
        s.pad(4)
        o = len(s.b)
        s.b += struct.pack('<I', len(e)) + e + b'\0'
        return o

    def packstruct(s, oi, d):
        ob = s.sc.objects[oi]
        out = bytearray(ob['size'])
        for f in ob['fields']:
            if f['base'] in SC:
                struct.pack_into('<' + SC[f['base']][0], out, f['offset'], d[f['name']])
            else:
                sub = s.packstruct(f['index'], d[f['name']])
                out[f['offset']:f['offset'] + len(sub)] = sub
        return bytes(out)

    def table(s, oi, d, oldp=None):
        ob = s.sc.objects[oi]
        lay = []
        for f in ob['fields']:
            v = d.get(f['name'])
            bt = f['base']
            if bt in SC:
                dv = f['dr'] if bt in (11, 12) else f['di']
                if v is None or v == dv:
                    continue
                lay.append((f, SC[bt][1], SC[bt][1]))
            elif v is None:
                continue
            elif bt == 15 and s.sc.objects[f['index']]['struct']:
                so = s.sc.objects[f['index']]
                lay.append((f, so['size'], so['align']))
            else:
                lay.append((f, 4, 4))
        order = sorted(lay, key=lambda x: -x[2])
        cur = 4
        pos = {}
        for f, sz, al in order:
            while cur % al:
                cur += 1
            pos[f['id']] = cur
            cur += sz
        while cur % 4:
            cur += 1
        mal = max([4] + [x[2] for x in lay])
        s.pad(mal)
        o = len(s.b)
        s.b += bytes(cur)
        nf = max([f['id'] for f in ob['fields']] + [-1]) + 1
        offs = [pos.get(i, 0) for i in range(nf)]
        while offs and offs[-1] == 0:
            offs.pop()
        s.pend.append((o, (cur, tuple(offs))))
        for f, sz, al in lay:
            at = o + pos[f['id']]
            v = d[f['name']]
            bt = f['base']
            if bt in SC:
                struct.pack_into('<' + SC[bt][0], s.b, at, v)
            elif bt == 13:
                if v in s.oldstr:
                    s.fix.append((at, s.oldstr[v]))
                else:
                    s.setoff(at, s.string(v))
            elif bt == 15:
                if s.sc.objects[f['index']]['struct']:
                    s.b[at:at + sz] = s.packstruct(f['index'], v)
                else:
                    s.child(at, f['index'], v, oldp.get(f['name']) if oldp else None)
            elif bt == 14:
                et = f['elem']
                if et in SC:
                    fmt, esz = SC[et]
                    s.pad(4)
                    s.pad(esz, 4)
                    vo = len(s.b)
                    s.b += struct.pack('<I', len(v)) + struct.pack('<%d%s' % (len(v), fmt), *v)
                    s.setoff(at, vo)
                elif et == 15 and s.sc.objects[f['index']]['struct']:
                    so = s.sc.objects[f['index']]
                    s.pad(4)
                    s.pad(so['align'], 4)
                    vo = len(s.b)
                    s.b += struct.pack('<I', len(v)) + b''.join(s.packstruct(f['index'], e) for e in v)
                    s.setoff(at, vo)
                else:
                    s.pad(4)
                    vo = len(s.b)
                    s.b += struct.pack('<I', len(v)) + bytes(4 * len(v))
                    s.setoff(at, vo)
                    ov = (oldp.get(f['name']) if oldp else None) or []
                    for k, e in enumerate(v):
                        if et == 13:
                            if e in s.oldstr:
                                s.fix.append((vo + 4 + 4 * k, s.oldstr[e]))
                            else:
                                s.setoff(vo + 4 + 4 * k, s.string(e))
                        else:
                            s.child(vo + 4 + 4 * k, f['index'], e, ov[k] if k < len(ov) else None)
            else:
                raise ValueError('type %d' % bt)
        return o

    def child(s, at, oi, v, oldp):
        if oldp is not None and strip(oldp) == v:
            s.fix.append((at, oldp['@']))
        else:
            s.setoff(at, s.table(oi, v, oldp))

    def finish(s, d, oldp=None):
        root = s.table(s.sc.byname[s.sc.root], d, oldp)
        struct.pack_into('<I', s.b, 0, root)
        for o, key in s.pend:
            if key not in s.vts:
                s.pad(2)
                s.vts[key] = len(s.b)
                s.b += struct.pack('<HH', 4 + 2 * len(key[1]), key[0]) + b''.join(struct.pack('<H', x) for x in key[1])
            struct.pack_into('<i', s.b, o, o - s.vts[key])
        s.pad(8)
        return bytes(s.b)


def encode(sc, d):
    return Enc(sc).finish(d)


def inplace(sc, buf, oi, d, oldp):
    for f in sc.objects[oi]['fields']:
        n = f['name']
        bt = f['base']
        v, o = d.get(n), oldp.get(n)
        if bt in SC:
            if v != o and oldp.get('@' + n) is not None:
                struct.pack_into('<' + SC[bt][0], buf, oldp['@' + n], v)
        elif bt == 15 and isinstance(v, dict) and isinstance(o, dict) and not sc.objects[f['index']]['struct']:
            inplace(sc, buf, f['index'], v, o)
        elif bt == 14 and f['elem'] == 15 and v and o and not sc.objects[f['index']]['struct']:
            for a, b in zip(v, o):
                inplace(sc, buf, f['index'], a, b)


def prepend(sc, old, d):
    oldp = sc.decode(old, pos=True)
    if strip(oldp) == d:
        return old
    assert struct.unpack_from('<I', old, 0)[0] == 4
    buf = bytearray(old)
    inplace(sc, buf, sc.byname[sc.root], d, oldp)
    old = bytes(buf)
    oldp = sc.decode(old, pos=True)
    if strip(oldp) == d:
        return old
    e = Enc(sc)
    e.oldstr = dict(sc.strpos)
    blk = bytearray(e.finish(d, oldp))
    while (len(blk) - 4) % 8:
        blk += b'\0'
    n = len(blk) - 4
    for at, p in e.fix:
        struct.pack_into('<I', blk, at, p + n - at)
    out = bytes(blk) + old[4:]
    assert sc.decode(out) == d
    return out


def load(bfbs, binf, pos=False):
    sc = Schema(open(bfbs, 'rb').read())
    return sc, sc.decode(open(binf, 'rb').read(), pos)


if __name__ == '__main__':
    sc, d = load(sys.argv[1], sys.argv[2])
    if len(sys.argv) > 3 and sys.argv[3] == 'rt':
        e = encode(sc, d)
        print('roundtrip', sc.decode(e) == d, len(open(sys.argv[2], 'rb').read()), len(e))
    elif len(sys.argv) > 3 and sys.argv[3] == 'schema':
        for o in sc.objects:
            print(o['name'], [(f['name'], f['base'], f['elem'], f['index']) for f in o['fields']])
        for e in sc.enums:
            print('enum', e['name'], len(e['vals']))
    else:
        json.dump(d, sys.stdout, indent=1, ensure_ascii=False)
