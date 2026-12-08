#!/usr/bin/env python3
import json, os, re, struct

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('POKEDIAMOND', os.path.expanduser('~/AI/pret/pokediamond'))
CMD = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'cmdsizes.json'))).items()}
JUMPS = {0x16: (4,), 0x1A: (4,), 0x17: (1, 4), 0x18: (1, 4), 0x19: (1, 4), 0x1C: (1, 4), 0x1D: (1, 4)}
ENDS = {0x02, 0x16, 0x1B}


def scr_path(n, root=ROOT):
    return os.path.join(root, 'files/fielddata/script/scr_seq_release/narc_%04d.bin' % n)


def evt_path(n, root=ROOT):
    return os.path.join(root, 'files/fielddata/eventdata/zone_event_release/narc_%04d.bin' % n)


def maps(root=ROOT):
    out = []
    for l in open(os.path.join(root, 'arm9/src/map_header.c')):
        m = re.search(r'scr_seq_release_narc_(\d+)_bin, NARC_scr_seq_release_narc_(\d+)_bin.*zone_event_release_narc_(\d+)_bin.*// (MAP_\w+)', l)
        if m:
            out.append({'id': len(out), 'scr': int(m.group(1)), 'ini': int(m.group(2)), 'evt': int(m.group(3)), 'name': m.group(4)})
    return out


def script_offsets(b):
    offs = []
    i = 0
    lim = len(b)
    while i + 4 <= lim and b[i:i + 2] != b'\x13\xfd':
        o = i + 4 + struct.unpack_from('<i', b, i)[0]
        offs.append(o)
        lim = min(lim, o)
        i += 4
    return offs, i + (2 if b[i:i + 2] == b'\x13\xfd' else 0)


def cmd_len(b, p):
    c = struct.unpack_from('<H', b, p)[0]
    if c in JUMPS:
        return 2 + sum(JUMPS[c])
    if c == 0x23E:
        s = struct.unpack_from('<H', b, p + 2)[0]
        return 4 + (2 if s in (1, 2, 3) else 4 if s in (5, 6) else 0)
    if c == 0x235:
        s = struct.unpack_from('<H', b, p + 2)[0]
        return 4 + 2 * {0: 1, 1: 3, 2: 0, 3: 3, 4: 2, 5: 3, 6: 1}.get(s, 0)
    if c == 0x237:
        s = struct.unpack_from('<H', b, p + 2)[0]
        return 4 + (6 if s in (0, 1) else 0)
    if c == 0x27C:
        s = struct.unpack_from('<H', b, p + 2)[0]
        return 4 + (2 if s in (0, 1, 2) else 0)
    if c == 0x294:
        return 4
    if c not in CMD:
        raise ValueError('unknown command %04X at %X' % (c, p))
    return 2 + sum(CMD[c]['sizes'])


def disasm(b, start, limit=4000):
    seen = set()
    todo = [start]
    out = {}
    while todo and len(out) < limit:
        p = todo.pop()
        while p not in seen and p + 2 <= len(b):
            seen.add(p)
            c = struct.unpack_from('<H', b, p)[0]
            try:
                n = cmd_len(b, p)
            except ValueError:
                out[p] = (c, 'BAD', [])
                break
            args = []
            q = p + 2
            sizes = JUMPS.get(c) or CMD.get(c, {}).get('sizes', [])
            if c in (0x23E, 0x235, 0x237, 0x27C, 0x294):
                sizes = [2] * ((n - 2) // 2)
            for s in sizes:
                args.append(int.from_bytes(b[q:q + s], 'little', signed=(s == 4)))
                q += s
            if c in JUMPS:
                tgt = p + n + args[-1]
                args[-1] = ('->', tgt)
                todo.append(tgt)
            out[p] = (c, CMD.get(c, {}).get('name', '?'), args)
            if c in ENDS:
                break
            p += n
    return out


def fmt(d):
    lines = []
    for p in sorted(d):
        c, name, args = d[p]
        a = ', '.join(('L_%X' % x[1]) if isinstance(x, tuple) else ('0x%X' % x) for x in args)
        lines.append('%5X  %04X %-28s %s' % (p, c, name.replace('ScrCmd_', ''), a))
    return '\n'.join(lines)


def init_entries(b):
    out = []
    p = 0
    while b[p] != 0:
        t = b[p]
        v = struct.unpack_from('<I', b, p + 1)[0]
        out.append((t, v & 0xFFFF if t != 1 else v, p))
        p += 5
    return out, p


def objects(evtb):
    p = 0
    n = struct.unpack_from('<I', evtb, p)[0]
    p += 4 + n * 20
    n = struct.unpack_from('<I', evtb, p)[0]
    p += 4
    res = []
    for k in range(n):
        lid, gfx, mv, tt, flag, scr, d = struct.unpack_from('<HHHHHHh', evtb, p + k * 32)
        res.append({'lid': lid, 'gfx': gfx, 'flag': flag, 'script': scr, 'off': p + k * 32})
    return res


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

    def setflag(self, f):
        return self.h(0x1E, f)

    def clearflag(self, f):
        return self.h(0x1F, f)

    def checkflag(self, f):
        return self.h(0x20, f)

    def if_unset_goto(self, f, t):
        return self.checkflag(f).goto_if(0, t)

    def if_set_goto(self, f, t):
        return self.checkflag(f).goto_if(1, t)

    def setvar(self, v, x):
        return self.h(0x28, v, x)

    def cmpvar(self, v, x):
        return self.h(0x11, v, x)

    def raw(self, bs):
        self.b += bs
        return self

    def link(self, base, externals):
        for at, t in self.fix:
            if isinstance(t, str):
                dst = base + self.labels[t]
            else:
                dst = externals[t] if not isinstance(t, int) else t
            struct.pack_into('<i', self.b, at, dst - (base + at + 4))
        return bytes(self.b)


def append_code(b, asm, externals=None):
    b = bytearray(b)
    while len(b) % 2:
        b.append(0)
    base = len(b)
    b += asm.link(base, externals or {})
    return b, base


def redirect_script(b, idx, new_off):
    i = (idx - 1) * 4
    struct.pack_into('<i', b, i, new_off - (i + 4))


def add_script_entry(b, new_off_rel_to_old):
    offs, tbl_end = script_offsets(b)
    n = len(offs)
    nb = bytearray(b[:n * 4]) + b'\0\0\0\0' + b[n * 4:]
    for k in range(n):
        v = struct.unpack_from('<i', nb, k * 4)[0]
        struct.pack_into('<i', nb, k * 4, v + 4)
    struct.pack_into('<i', nb, n * 4, new_off_rel_to_old + 4 - (n * 4 + 4))
    return nb, n + 1
