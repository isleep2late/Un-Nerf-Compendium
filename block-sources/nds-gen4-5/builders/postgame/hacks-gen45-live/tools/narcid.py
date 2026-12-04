import struct
u32=lambda b,o: struct.unpack_from('<I',b,o)[0]
def narc_index(A, ram, path):
    s = A.find(path.encode()+b'\0')
    while s >= 0 and A[s-1] != 0:   # must be a whole string
        s = A.find(path.encode()+b'\0', s+1)
    if s < 0: raise SystemExit('path %s not in arm9' % path)
    sa = ram + s
    ptrs = [i for i in range(0, len(A)-3, 4) if u32(A, i) == sa]
    if len(ptrs) != 1: raise SystemExit('path %s pointer found %d times' % (path, len(ptrs)))
    p = ptrs[0]
    def isstr(v):
        o = v - ram
        if not (0 <= o < len(A)): return False
        e = A.find(b'\0', o)
        t = A[o:e]
        return 3 <= len(t) < 80 and all(32 < c < 127 for c in t) and (t.endswith(b'.narc') or t[:2] == b'a/' or b'/' in t)
    q = p
    while q >= 4 and isstr(u32(A, q-4)): q -= 4
    return (p - q)//4, q + ram
