import struct

from g4lib import sha1, u16

DP_SCR = 'fielddata/script/scr_seq_release.narc'
DP_MSG = 'msgdata/msg.narc'
DP_EVT = 'fielddata/eventdata/zone_event_release.narc'
STARTER_VAR = 0x4030
RESULT = 0x800C


class Asm:
    def __init__(self):
        self.b = bytearray()
        self.fix = []
        self.labels = {}

    def h(self, *xs):
        for x in xs:
            self.b += struct.pack('<H', x & 0xFFFF)
        return self

    def by(self, x):
        self.b.append(x & 0xFF)
        return self

    def label(self, name):
        self.labels[name] = len(self.b)
        return self

    def rel(self, target):
        self.fix.append((len(self.b), target))
        self.b += b'\0\0\0\0'
        return self

    def end(self):
        return self.h(0x02)

    def ret(self):
        return self.h(0x1B)

    def goto(self, t):
        return self.h(0x16).rel(t)

    def call(self, t):
        return self.h(0x1A).rel(t)

    def goto_if(self, cond, t):
        return self.h(0x1C).by(cond).rel(t)

    def call_if(self, cond, t):
        return self.h(0x1D).by(cond).rel(t)

    def if_eq_goto(self, var, val, t):
        return self.h(0x11, var, val).goto_if(1, t)

    def if_eq_call(self, var, val, t):
        return self.h(0x11, var, val).call_if(1, t)

    def setflag(self, f):
        return self.h(0x1E, f)

    def clearflag(self, f):
        return self.h(0x1F, f)

    def if_flag_goto(self, f, set_, t):
        return self.h(0x20, f).goto_if(1 if set_ else 0, t)

    def msg(self, i):
        return self.h(0x2C).by(i)

    def link(self, base):
        for at, t in self.fix:
            dst = base + self.labels[t] if isinstance(t, str) else t
            struct.pack_into('<i', self.b, at, dst - (base + at + 4))
        return bytes(self.b)


def entries(b):
    offs = []
    i = 0
    while u16(b, i) != 0xFD13:
        offs.append(i + 4 + struct.unpack_from('<i', b, i)[0])
        i += 4
    return offs


def append(b, asm):
    b = bytearray(b)
    while len(b) % 2:
        b.append(0)
    base = len(b)
    b += asm.link(base)
    return b, base


def set_entry(b, idx, off):
    i = (idx - 1) * 4
    struct.pack_into('<i', b, i, off - (i + 4))


def add_entry(b):
    n = len(entries(b))
    nb = bytearray(b[:4 * n]) + b'\0\0\0\0' + b[4 * n:]
    for k in range(n):
        struct.pack_into('<i', nb, 4 * k, struct.unpack_from('<i', nb, 4 * k)[0] + 4)
    struct.pack_into('<i', nb, 4 * n, len(nb) - (4 * n + 4))
    return nb, n + 1


def object_script(rom, evt, lid, gfx, old, new):
    b = bytearray(rom.member(DP_EVT, evt))
    p = 4 + struct.unpack_from('<I', b, 0)[0] * 20
    n = struct.unpack_from('<I', b, p)[0]
    for k in range(n):
        o = p + 4 + 32 * k
        if u16(b, o) == lid:
            if u16(b, o + 2) != gfx or u16(b, o + 10) != old:
                raise SystemExit('object %d in event file %d is not as expected' % (lid, evt))
            struct.pack_into('<H', b, o + 10, new)
            rom.set_member(DP_EVT, evt, bytes(b))
            return
    raise SystemExit('object %d not in event file %d' % (lid, evt))


def member(rom, i, want):
    m = rom.member(DP_SCR, i)
    if sha1(m) != want:
        raise SystemExit('script member %d is not the retail one' % i)
    return m


def starters(rom, g, texts):
    c = g['verity']
    got, full, taken = rom.add_lines(DP_MSG, c['bank'], texts)
    b, new_entry = add_entry(member(rom, c['scr'], c['sha1']))
    e = entries(b)
    talk, trans = e[c['talk'] - 1], e[c['trans'] - 1]
    if b[talk:talk + 6] != bytes.fromhex('4900dc056000') or b[trans:trans + 4] != bytes.fromhex('4d010040') or e[-1] != len(b):
        raise SystemExit('Lake Verity scripts are not as expected')
    fl = g['starter_flags']
    sp = g['starters']
    a = Asm()
    a.label('brief')
    a.h(0xDE, 0x8000).if_eq_goto(0x8000, 0, talk)
    a.h(0x49, 0x5DC).h(0x60)
    for s, f in zip(sp, fl):
        a.if_eq_call(0x8000, s, 'mark%d' % s)
    a.h(0x177, RESULT).if_eq_goto(RESULT, 6, 'full')
    a.h(0xBC, 6, 1, 0, 0).h(0xBD).h(0xB4).h(0xB5).h(0xA1).h(0xBC, 6, 1, 1, 0).h(0xBD)
    a.h(0xDE, 0x8001).h(0x29, STARTER_VAR, 0x8000)
    for s in sp:
        a.if_eq_goto(0x8001, s, 'try%d' % s)
    a.goto('end')
    for s, f in zip(sp, fl):
        a.label('mark%d' % s).setflag(f).ret()
        a.label('try%d' % s).if_flag_goto(f, True, 'taken').setflag(f).goto('give')
    a.label('give')
    a.h(0x96, 0x8001, 5, 0, RESULT).h(0xCD).by(0).h(0xDA).by(1).h(0x8001, 0).by(0).h(0x4E, 0x486).msg(got).h(0x4F).h(0x31).h(0x34)
    for f in fl:
        a.if_flag_goto(f, False, 'end')
    a.setflag(c['hide_flag']).h(0x65, c['lid']).goto('end')
    a.label('taken').msg(taken).h(0x31).h(0x34).goto('end')
    a.label('full').msg(full).h(0x31).h(0x34).goto('end')
    a.label('end').h(0x61).end()
    a.label('reveal')
    a.h(0xDE, 0x4000).if_eq_goto(0x4000, 0, trans)
    for f in fl:
        a.if_flag_goto(f, False, 'show')
    a.goto(trans)
    a.label('show').clearflag(c['hide_flag']).goto(trans)
    nb, base = append(b, a)
    set_entry(nb, new_entry, base + a.labels['brief'])
    set_entry(nb, c['trans'], base + a.labels['reveal'])
    rom.set_member(DP_SCR, c['scr'], nb)
    object_script(rom, c['evt'], c['lid'], 174, c['talk'], new_entry)
    return {'bank': c['bank'], 'lines': [got, full, taken], 'flags': [hex(f) for f in fl], 'script': c['scr'], 'entry': new_entry, 'code_at': hex(base)}


def self_trade(rom, g, text):
    t = g['trade']
    ask, = rom.add_lines(DP_MSG, t['bank'], [text])
    b = member(rom, t['scr'], t['sha1'])
    e = entries(b)
    s = e[t['entry'] - 1]
    p = s + t['goto_if']
    if b[p:p + 3] != bytes.fromhex('1c0001'):
        raise SystemExit('trader done-flag branch not as expected')
    done = p + 7 + struct.unpack_from('<i', b, p + 3)[0]
    a = Asm()
    a.label('ask').msg(ask).h(0x3E, RESULT).if_eq_goto(RESULT, 0, 'self').goto(done)
    a.label('self').h(0x34).h(0xBC, 6, 1, 0, 0).h(0xBD).h(0x2A5).h(0x193, RESULT).h(0xA1).h(0xBC, 6, 1, 1, 0).h(0xBD)
    a.if_eq_goto(RESULT, 0xFF, 'end')
    a.h(0x29, 0x8004, RESULT).h(0x198, 0x8004, 0x8005)
    a.if_eq_goto(0x8005, 0, 'end').if_eq_goto(0x8005, 494, 'end')
    a.h(0x226).by(t['id']).h(0x26, 0x8004, 0x80).h(0x229, 0x8004).h(0x22A).h(0x61).end()
    a.label('end').h(0x61).end()
    nb, base = append(b, a)
    struct.pack_into('<i', nb, p + 3, base + a.labels['ask'] - (p + 7))
    rom.set_member(DP_SCR, t['scr'], nb)
    return {'bank': t['bank'], 'line': ask, 'script': t['scr'], 'trade': t['id'], 'code_at': hex(base)}
