#!/usr/bin/env python3
"""List romfs files (and NARC members) that differ between ROMs. usage: fsdiff.py A B [C ...] -- compares each to A."""
import sys, struct, ndspy.rom, ndspy.narc
def files(p):
    r = ndspy.rom.NintendoDSRom.fromFile(p)
    out = {}
    for i, f in enumerate(r.files):
        name = r.filenames.filenameOf(i) or ('#%d' % i)
        out[name] = f
    return r, out
def members(b):
    try:
        n = ndspy.narc.NARC(b); return n.files
    except Exception: return None
if __name__ == '__main__':
    ra, A = files(sys.argv[1])
    others = [files(p)[1] for p in sys.argv[2:]]
    for name in sorted(A):
        vals = [o.get(name) for o in others]
        if all(v == A[name] for v in vals): continue
        ma = members(A[name]) if name.endswith('.narc') or '/' in name else None
        line = name
        if ma is not None:
            for k, o in enumerate(vals):
                mb = members(o) if o is not None else None
                if mb is None: line += ' | [%d] whole' % k; continue
                dif = [j for j in range(max(len(ma), len(mb))) if (ma[j] if j < len(ma) else None) != (mb[j] if j < len(mb) else None)]
                line += ' | [%d] %d/%d members: %s' % (k, len(dif), len(ma), ','.join(map(str, dif[:40])) + ('...' if len(dif) > 40 else ''))
        else:
            line += ' | ' + ' '.join('[%d]%s' % (k, 'same' if v == A[name] else 'diff') for k, v in enumerate(vals))
        print(line)
