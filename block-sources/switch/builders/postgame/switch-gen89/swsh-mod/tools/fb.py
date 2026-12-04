import struct

class Table:
    def __init__(self, buf, pos):
        self.buf = buf
        self.pos = pos
        vt = pos - struct.unpack_from('<i', buf, pos)[0]
        self.vt = vt
        self.vtlen, self.objlen = struct.unpack_from('<HH', buf, vt)

    def off(self, i):
        o = 4 + 2 * i
        if o >= self.vtlen:
            return 0
        return struct.unpack_from('<H', self.buf, self.vt + o)[0]

    def get(self, i, fmt, default=0):
        o = self.off(i)
        if not o:
            return default
        return struct.unpack_from('<' + fmt, self.buf, self.pos + o)[0]

    def field_pos(self, i):
        o = self.off(i)
        return self.pos + o if o else None

    def vector_tables(self, i):
        o = self.off(i)
        p = self.pos + o
        vp = p + struct.unpack_from('<I', self.buf, p)[0]
        n = struct.unpack_from('<I', self.buf, vp)[0]
        out = []
        for k in range(n):
            ep = vp + 4 + 4 * k
            out.append(Table(self.buf, ep + struct.unpack_from('<I', self.buf, ep)[0]))
        return out

def root(buf):
    return Table(buf, struct.unpack_from('<I', buf, 0)[0])

GIFT = ['IsEgg:i','Form:B','DynamaxLevel:B','BallItemID:i','Field_04:B','Hash1:Q','CanGigantamax:?','HeldItem:i','Level:B','Species:i','Field_0A:B','MemoryCode:B','MemoryData:H','MemoryFeel:B','MemoryLevel:B','OtNameID:Q','OtGender:i','ShinyLock:i','Nature:i','Gender:B','IV_SPE:b','IV_ATK:b','IV_DEF:b','IV_HP:b','IV_SPA:b','IV_SPD:b','Ability:i','SpecialMove:i']

def gifts(buf):
    r = root(buf)
    out = []
    for t in r.vector_tables(0):
        d = {}
        for i, f in enumerate(GIFT):
            n, fmt = f.split(':')
            d[n] = t.get(i, fmt)
        d['_t'] = t
        out.append(d)
    return out
