import struct, sys, json, glob, os


class R:
    def __init__(s, b):
        s.b = b

    def u32(s, o):
        return struct.unpack_from('<I', s.b, o)[0]

    def fld(s, p, i):
        vt = p - struct.unpack_from('<i', s.b, p)[0]
        vs = struct.unpack_from('<H', s.b, vt)[0]
        if 4 + 2 * i >= vs:
            return 0
        v = struct.unpack_from('<H', s.b, vt + 4 + 2 * i)[0]
        return p + v if v else 0

    def nf(s, p):
        vt = p - struct.unpack_from('<i', s.b, p)[0]
        return (struct.unpack_from('<H', s.b, vt)[0] - 4) // 2

    def i32(s, p, i):
        o = s.fld(p, i)
        return struct.unpack_from('<i', s.b, o)[0] if o else 0

    def tab(s, p, i):
        o = s.fld(p, i)
        return o + s.u32(o) if o else 0

    def str_(s, o):
        n = s.u32(o)
        return s.b[o + 4:o + 4 + n].decode('utf8')

    def string(s, p, i):
        o = s.fld(p, i)
        return s.str_(o + s.u32(o)) if o else None

    def vec(s, p, i):
        o = s.fld(p, i)
        if not o:
            return None
        v = o + s.u32(o)
        return [v + 4 + 4 * k + s.u32(v + 4 + 4 * k) for k in range(s.u32(v))]

    def strs(s, p, i):
        v = s.vec(p, i)
        return None if v is None else [s.str_(x) for x in v]


def parse(b, pos=False):
    r = R(b)
    root = r.u32(0)
    out = []
    for w in r.vec(root, 0) or []:
        assert r.nf(w) <= 1
        t = r.tab(w, 0)
        assert r.nf(t) <= 3, r.nf(t)
        tr = {'type': r.i32(t, 0), 'args': r.strs(t, 1), 'seqs': []}
        if pos:
            ao = r.fld(t, 1)
            tr['@'] = w
            tr['@args'] = ao + r.u32(ao) if ao else None
            tr['@n'] = len(r.vec(t, 2) or [])
        for sq in r.vec(t, 2) or []:
            assert r.nf(sq) <= 2
            cgs = []
            for cg in r.vec(sq, 0) or []:
                assert r.nf(cg) <= 1
                cs = []
                for c in r.vec(cg, 0) or []:
                    assert r.nf(c) <= 3
                    cs.append({'name': r.string(c, 0), 'op': r.i32(c, 1), 'args': r.strs(c, 2)})
                cgs.append(cs)
            mgs = []
            for mg in r.vec(sq, 1) or []:
                assert r.nf(mg) <= 1
                ms = []
                for m in r.vec(mg, 0) or []:
                    assert r.nf(m) <= 2
                    ms.append({'type': r.i32(m, 0), 'args': r.strs(m, 1)})
                mgs.append(ms)
            tr['seqs'].append({'conds': cgs, 'cmds': mgs})
            if pos:
                tr['seqs'][-1]['@'] = sq
        out.append(tr)
    return out


class W:
    def __init__(s):
        s.b = bytearray()
        s.vts = {}

    def pad(s, a):
        while len(s.b) % a:
            s.b.append(0)

    def string(s, t):
        e = t.encode('utf8')
        s.pad(4)
        o = len(s.b)
        s.b += struct.pack('<I', len(e)) + e + b'\0'
        s.pad(4)
        return o

    def vec(s, n):
        s.pad(4)
        o = len(s.b)
        s.b += struct.pack('<I', n) + bytes(4 * n)
        return o

    def setoff(s, at, target):
        struct.pack_into('<I', s.b, at, target - at)

    def table(s, kinds):
        s.pad(4)
        o = len(s.b)
        s.b += bytes(4 + 4 * kinds)
        return o

    def fin_table(s, o, present):
        ts = 4 + 4 * len(present)
        offs = []
        k = 0
        for p in present:
            offs.append(4 + 4 * k if p else 0)
            k += 1
        while offs and offs[-1] == 0:
            offs.pop()
        key = (ts, tuple(offs))
        s.pending = getattr(s, 'pending', [])
        s.pending.append((o, key))

    def later(s, at, t):
        s.strs = getattr(s, 'strs', [])
        s.strs.append((at, t))

    def finish(s):
        done = {}
        for at, t in getattr(s, 'strs', []):
            if t not in done:
                done[t] = s.string(t)
            s.setoff(at, done[t])
        for o, key in s.pending:
            if key not in s.vts:
                s.pad(2)
                s.vts[key] = len(s.b)
                s.b += struct.pack('<HH', 4 + 2 * len(key[1]), key[0]) + b''.join(struct.pack('<H', x) for x in key[1])
            struct.pack_into('<i', s.b, o, o - s.vts[key])
        s.pad(4)
        return bytes(s.b)


def build(trs, fix=None):
    w = W()
    w.b += bytes(4)

    def strvec(lst):
        v = w.vec(len(lst))
        for k, t in enumerate(lst):
            w.later(v + 4 + 4 * k, t)
        return v

    def tabvec(lst, fn):
        v = w.vec(len(lst))
        for k, t in enumerate(lst):
            to = fn(t)
            w.setoff(v + 4 + 4 * k, to)
        return v

    def cmd(m):
        o = w.table(2)
        struct.pack_into('<i', w.b, o + 4, m['type'])
        if m['args'] is not None:
            w.setoff(o + 8, strvec(m['args']))
        w.fin_table(o, [True, m['args'] is not None])
        return o

    def cond(c):
        o = w.table(3)
        if c['name'] is not None:
            w.later(o + 4, c['name'])
        struct.pack_into('<i', w.b, o + 8, c['op'])
        if c['args'] is not None:
            w.setoff(o + 12, strvec(c['args']))
        w.fin_table(o, [c['name'] is not None, True, c['args'] is not None])
        return o

    def grp(fn):
        def g(lst):
            o = w.table(1)
            w.setoff(o + 4, tabvec(lst, fn))
            w.fin_table(o, [True])
            return o
        return g

    def seqref(at, sq):
        if fix is not None and '@' in sq:
            fix.append((at, sq['@']))
        else:
            w.setoff(at, seq(sq))

    def seq(sq):
        o = w.table(2)
        w.setoff(o + 4, tabvec(sq['conds'], grp(cond)))
        w.setoff(o + 8, tabvec(sq['cmds'], grp(cmd)))
        w.fin_table(o, [True, True])
        return o

    def trig(t):
        wo = w.table(1)
        o = w.table(3)
        w.setoff(wo + 4, o)
        w.fin_table(wo, [True])
        struct.pack_into('<i', w.b, o + 4, t['type'])
        if t['args'] is not None:
            if fix is not None and t.get('@args'):
                fix.append((o + 8, t['@args']))
            else:
                w.setoff(o + 8, strvec(t['args']))
        v = w.vec(len(t['seqs']))
        w.setoff(o + 12, v)
        for k, sq in enumerate(t['seqs']):
            seqref(v + 4 + 4 * k, sq)
        w.fin_table(o, [True, t['args'] is not None, True])
        return wo

    def trigref(at, t):
        if fix is not None and '@' in t and len(t['seqs']) == t['@n'] and all('@' in sq for sq in t['seqs']):
            fix.append((at, t['@']))
        else:
            w.setoff(at, trig(t))

    root = w.table(1)
    struct.pack_into('<I', w.b, 0, root)
    v = w.vec(len(trs))
    w.setoff(root + 4, v)
    for k, t in enumerate(trs):
        trigref(v + 4 + 4 * k, t)
    w.fin_table(root, [True])
    out = w.finish()
    while (len(out) - 4) % 8:
        out += b'\0\0'
    return out


def strip(x):
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items() if not k.startswith('@')}
    if isinstance(x, list):
        return [strip(v) for v in x]
    return x


def prepend(old, trs):
    assert struct.unpack_from('<I', old, 0)[0] == 4
    fix = []
    blk = bytearray(build(trs, fix))
    n = len(blk) - 4
    assert n % 8 == 0
    for at, p in fix:
        struct.pack_into('<I', blk, at, p + n - at)
    out = bytes(blk) + old[4:]
    assert parse(out) == strip(trs)
    return out


if __name__ == '__main__':
    if sys.argv[1] == 'dump':
        for p in sys.argv[2:]:
            for i, t in enumerate(parse(open(p, 'rb').read())):
                print(os.path.basename(p), i, 'T', t['type'], t['args'])
                for sq in t['seqs']:
                    for cg in sq['conds']:
                        print('    IF', ' & '.join('%s/%d%s' % (c['name'], c['op'], c['args'] or '') for c in cg))
                    for mg in sq['cmds']:
                        for m in mg:
                            print('      CMD', m['type'], m['args'])
                        print('      --')
    elif sys.argv[1] == 'rt':
        bad = 0
        for p in sys.argv[2:]:
            b = open(p, 'rb').read()
            a = parse(b)
            c = parse(build(a))
            if a != c:
                bad += 1
                print('MISMATCH', p)
        print('roundtrip files', len(sys.argv) - 2, 'bad', bad)
