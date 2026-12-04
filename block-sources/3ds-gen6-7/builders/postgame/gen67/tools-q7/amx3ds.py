import struct
import zlib


def u16(b, o):
    return struct.unpack_from("<H", b, o)[0]


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def s32(b, o):
    return struct.unpack_from("<i", b, o)[0]


def align(x, a):
    return (x + a - 1) // a * a


def lz11_decompress(src):
    if src[0] != 0x11:
        raise ValueError("not LZ11")
    size = src[1] | src[2] << 8 | src[3] << 16
    p = 4
    if size == 0:
        size = u32(src, 4)
        p = 8
    out = bytearray()
    while len(out) < size:
        flags = src[p]
        p += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if flags & (0x80 >> bit):
                b0 = src[p]
                ind = b0 >> 4
                if ind == 0:
                    ln = ((b0 & 0xF) << 4 | src[p + 1] >> 4) + 0x11
                    disp = ((src[p + 1] & 0xF) << 8 | src[p + 2]) + 1
                    p += 3
                elif ind == 1:
                    ln = ((b0 & 0xF) << 12 | src[p + 1] << 4 | src[p + 2] >> 4) + 0x111
                    disp = ((src[p + 2] & 0xF) << 8 | src[p + 3]) + 1
                    p += 4
                else:
                    ln = ind + 1
                    disp = ((b0 & 0xF) << 8 | src[p + 1]) + 1
                    p += 2
                st = len(out) - disp
                for k in range(ln):
                    out.append(out[st + k])
            else:
                out.append(src[p])
                p += 1
    return bytes(out)


def lz11_compress(data):
    n = len(data)
    out = bytearray()
    if n < 0x1000000:
        out += bytes([0x11, n & 0xFF, n >> 8 & 0xFF, n >> 16 & 0xFF])
    else:
        out += bytes([0x11, 0, 0, 0]) + struct.pack("<I", n)
    heads = {}
    pos = 0
    while pos < n:
        flag_at = len(out)
        out.append(0)
        flags = 0
        for bit in range(8):
            if pos >= n:
                break
            best_len = 0
            best_disp = 0
            if pos + 3 <= n:
                key = data[pos:pos + 3]
                cands = heads.get(key, [])
                maxlen = min(0x10110, n - pos)
                for c in reversed(cands[-64:]):
                    d = pos - c
                    if d > 0x1000:
                        break
                    ln = 3
                    while ln < maxlen and data[c + ln] == data[pos + ln]:
                        ln += 1
                    if ln > best_len:
                        best_len = ln
                        best_disp = d
                        if ln == maxlen:
                            break
            if best_len >= 3:
                flags |= 0x80 >> bit
                d = best_disp - 1
                ln = best_len
                if ln <= 0x10:
                    out += bytes([(ln - 1) << 4 | d >> 8, d & 0xFF])
                elif ln <= 0x110:
                    v = ln - 0x11
                    out += bytes([v >> 4, (v & 0xF) << 4 | d >> 8, d & 0xFF])
                else:
                    v = ln - 0x111
                    out += bytes([0x10 | v >> 12, v >> 4 & 0xFF, (v & 0xF) << 4 | d >> 8, d & 0xFF])
                for k in range(pos, pos + ln):
                    if k + 3 <= n:
                        heads.setdefault(data[k:k + 3], []).append(k)
                pos += ln
            else:
                out.append(data[pos])
                if pos + 3 <= n:
                    heads.setdefault(data[pos:pos + 3], []).append(pos)
                pos += 1
        out[flag_at] = flags
    while len(out) % 4:
        out.append(0)
    return bytes(out)


class Garc:
    def __init__(self, data):
        self.raw = data
        assert data[:4] == b"CRAG"
        self.hsize = u32(data, 4)
        self.version = u16(data, 0x0A)
        self.data_off = u32(data, 0x10)
        self.pad = u32(data, 0x20) if self.version == 0x600 else 4
        o = self.hsize
        assert data[o:o + 4] == b"OTAF"
        fato_size = u32(data, o + 4)
        count = u16(data, o + 8)
        self.fato_off = o
        o2 = o + fato_size
        assert data[o2:o2 + 4] == b"BTAF"
        self.fatb_off = o2
        self.fatb_size = u32(data, o2 + 4)
        p = o2 + 12
        self.entries = []
        for i in range(count):
            vec = u32(data, p)
            p += 4
            subs = []
            for b in range(32):
                if vec >> b & 1:
                    s, e, ln = struct.unpack_from("<III", data, p)
                    subs.append((b, s, e, ln))
                    p += 12
            self.entries.append((vec, subs))
        self.fimb_off = o2 + self.fatb_size
        assert data[self.fimb_off:self.fimb_off + 4] == b"BMIF"

    def count(self):
        return len(self.entries)

    def get(self, i, sub=0):
        for b, s, e, ln in self.entries[i][1]:
            if b == sub:
                return self.raw[self.data_off + s:self.data_off + s + ln]
        raise KeyError((i, sub))

    def rebuild(self, replace):
        segs = []
        new_entries = []
        cur = 0
        largest = 0
        largest_pad = 0
        for i, (vec, subs) in enumerate(self.entries):
            ns = []
            for b, s, e, ln in subs:
                if (i, b) in replace:
                    blob = replace[(i, b)]
                    nl = len(blob)
                    src = None
                else:
                    blob = None
                    nl = ln
                    src = self.data_off + s
                end = align(cur + nl, self.pad)
                ns.append((b, cur, end, nl))
                segs.append((cur, nl, src, blob, end - cur - nl))
                largest = max(largest, nl)
                largest_pad = max(largest_pad, end - cur)
                cur = end
            new_entries.append((vec, ns))
        fatb = bytearray()
        for vec, ns in new_entries:
            fatb += struct.pack("<I", vec)
            for b, s, e, ln in ns:
                fatb += struct.pack("<III", s, e, ln)
        head = bytearray(self.raw[:self.fatb_off + 12])
        head += fatb
        assert len(head) == self.fimb_off
        fimb = bytearray(self.raw[self.fimb_off:self.fimb_off + 12])
        struct.pack_into("<I", fimb, 8, cur)
        head += fimb
        assert len(head) == self.data_off
        total = self.data_off + cur
        struct.pack_into("<I", head, 0x14, total)
        if self.version == 0x600:
            struct.pack_into("<II", head, 0x18, largest_pad, largest)
        else:
            struct.pack_into("<I", head, 0x18, largest)
        plan = [(0, len(head), None, bytes(head))]
        for cur_, nl, src, blob, padn in segs:
            t = self.data_off + cur_
            if blob is None:
                plan.append((t, nl, src, None))
            else:
                plan.append((t, nl, None, bytes(blob)))
            if padn:
                padsrc = None
                plan.append((t + nl, padn, None, b"\0" * padn))
        return plan, total


def materialize(plan, src, total):
    out = bytearray(total)
    for t, n, so, blob in plan:
        if blob is None:
            out[t:t + n] = src[so:so + n]
        else:
            out[t:t + n] = blob
    return bytes(out)


def mini_unpack(data, ident=None):
    if ident is not None and data[:2] != ident.encode():
        raise ValueError("mini ident %r" % data[:2])
    n = u16(data, 2)
    offs = [u32(data, 4 + 4 * i) for i in range(n + 1)]
    return data[:2].decode(), [data[offs[i]:offs[i + 1]] for i in range(n)]


def mini_pack(ident, files):
    n = len(files)
    head = bytearray(ident.encode() + struct.pack("<H", n))
    body = bytearray()
    start = 4 + 4 * (n + 1)
    offs = []
    for f in files:
        offs.append(start + len(body))
        body += f
        while len(body) % 4:
            body.append(0)
    offs.append(start + len(body))
    for o in offs:
        head += struct.pack("<I", o)
    return bytes(head + body)


def script_decompress(data, count):
    code = []
    f = 0
    j = 0
    x = 0
    while len(code) < count:
        b = data[f]
        f += 1
        v = b & 0x7F
        j += 1
        if j == 1:
            x = v - 0x80 if v & 0x40 else v
        else:
            x = (x << 7) | v
        if b & 0x80:
            continue
        code.append(x & 0xFFFFFFFF)
        j = 0
    return code, f


def script_compress_word(w):
    v = w - (1 << 32) if w & 0x80000000 else w
    for n in range(1, 6):
        lo = -(1 << (7 * n - 1))
        hi = (1 << (7 * n - 1))
        if lo <= v < hi:
            break
    if n == 5:
        v = w
    out = []
    for k in range(n - 1, -1, -1):
        out.append((v >> (7 * k)) & 0x7F)
    for k in range(n - 1):
        out[k] |= 0x80
    return bytes(out)


def script_compress(words):
    return b"".join(script_compress_word(w) for w in words)


class Script:
    def __init__(self, raw):
        self.raw = bytes(raw)
        self.length = u32(raw, 0)
        self.magic = u32(raw, 4)
        self.ptr_off = u16(raw, 8)
        self.ptr_count = u16(raw, 0x0A)
        self.ins_start = u32(raw, 0x0C)
        self.mov_start = u32(raw, 0x10)
        self.final = u32(raw, 0x14)
        self.alloc = u32(raw, 0x18)
        self.header = raw[:self.ins_start]
        count = (self.final - self.ins_start) // 4
        self.words, used = script_decompress(raw[self.ins_start:], count)
        self.used = used
        self.tail = raw[self.ins_start + used:self.length]
        self.after = raw[self.length:]

    @property
    def ncode(self):
        return (self.mov_start - self.ins_start) // 4

    def code(self):
        return self.words[:self.ncode]

    def data(self):
        return self.words[self.ncode:]

    def build(self, code, data=None, extra_alloc=0):
        if data is None:
            data = self.data()
        words = list(code) + list(data)
        comp = script_compress(words)
        head = bytearray(self.header)
        ins = self.ins_start
        mov = ins + 4 * len(code)
        fin = ins + 4 * len(words)
        delta = fin - self.final
        struct.pack_into("<I", head, 0, ins + len(comp) + len(self.tail))
        struct.pack_into("<I", head, 0x10, mov)
        struct.pack_into("<I", head, 0x14, fin)
        struct.pack_into("<I", head, 0x18, self.alloc + delta + extra_alloc)
        return bytes(head) + comp + self.tail

    def publics(self):
        out = []
        for o in range(u32(self.header, 0x20), u32(self.header, 0x24), 8):
            out.append(struct.unpack_from("<iI", self.header, o))
        return out

    def natives(self):
        return [u32(self.header, o + 4) for o in range(u32(self.header, 0x24), u32(self.header, 0x28), 8)]


NAMES = {
    0x01: "LOAD.pri", 0x02: "LOAD.alt", 0x03: "LOAD.S.pri", 0x04: "LOAD.S.alt", 0x05: "LREF.pri", 0x06: "LREF.alt",
    0x07: "LREF.S.pri", 0x08: "LREF.S.alt", 0x09: "LOAD.I", 0x0A: "LODB.I", 0x0B: "CONST.pri", 0x0C: "CONST.alt",
    0x0D: "ADDR.pri", 0x0E: "ADDR.alt", 0x0F: "STOR.pri", 0x10: "STOR.alt", 0x11: "STOR.S.pri", 0x12: "STOR.S.alt",
    0x13: "SREF.pri", 0x14: "SREF.alt", 0x15: "SREF.S.pri", 0x16: "SREF.S.alt", 0x17: "STOR.I", 0x18: "STRB.I",
    0x19: "LIDX", 0x1A: "LIDX.B", 0x1B: "IDXADDR", 0x1C: "IDXADDR.B", 0x1D: "ALIGN.pri", 0x1E: "ALIGN.alt",
    0x1F: "LCTRL", 0x20: "SCTRL", 0x21: "MOVE.pri", 0x22: "MOVE.alt", 0x23: "XCHG", 0x24: "PUSH.pri", 0x25: "PUSH.alt",
    0x26: "PUSH.R", 0x27: "PUSH.C", 0x28: "PUSH", 0x29: "PUSH.S", 0x2A: "POP.pri", 0x2B: "POP.alt", 0x2C: "STACK",
    0x2D: "HEAP", 0x2E: "PROC", 0x2F: "RET", 0x30: "RETN", 0x31: "CALL", 0x32: "CALL.pri", 0x33: "JUMP", 0x34: "JREL",
    0x35: "JZER", 0x36: "JNZ", 0x37: "JEQ", 0x38: "JNEQ", 0x39: "JLESS", 0x3A: "JLEQ", 0x3B: "JGRTR", 0x3C: "JGEQ",
    0x3D: "JSLESS", 0x3E: "JSLEQ", 0x3F: "JSGRTR", 0x40: "JSGEQ", 0x41: "SHL", 0x42: "SHR", 0x43: "SSHR",
    0x44: "SHL.C.pri", 0x45: "SHL.C.alt", 0x46: "SHR.C.pri", 0x47: "SHR.C.alt", 0x48: "SMUL", 0x49: "SDIV",
    0x4A: "SDIV.alt", 0x4B: "UMUL", 0x4C: "UDIV", 0x4D: "UDIV.alt", 0x4E: "ADD", 0x4F: "SUB", 0x50: "SUB.alt",
    0x51: "AND", 0x52: "OR", 0x53: "XOR", 0x54: "NOT", 0x55: "NEG", 0x56: "INVERT", 0x57: "ADD.C", 0x58: "SMUL.C",
    0x59: "ZERO.pri", 0x5A: "ZERO.alt", 0x5B: "ZERO", 0x5C: "ZERO.S", 0x5D: "SIGN.pri", 0x5E: "SIGN.alt", 0x5F: "EQ",
    0x60: "NEQ", 0x61: "LESS", 0x62: "LEQ", 0x63: "GRTR", 0x64: "GEQ", 0x65: "SLESS", 0x66: "SLEQ", 0x67: "SGRTR",
    0x68: "SGEQ", 0x69: "EQ.C.pri", 0x6A: "EQ.C.alt", 0x6B: "INC.pri", 0x6C: "INC.alt", 0x6D: "INC", 0x6E: "INC.S",
    0x6F: "INC.I", 0x70: "DEC.pri", 0x71: "DEC.alt", 0x72: "DEC", 0x73: "DEC.S", 0x74: "DEC.I", 0x75: "MOVS",
    0x76: "CMPS", 0x77: "FILL", 0x78: "HALT", 0x79: "BOUNDS", 0x7A: "SYSREQ.pri", 0x7B: "SYSREQ.C", 0x81: "SWITCH",
    0x82: "CASETBL", 0x83: "SWAP.pri", 0x84: "SWAP.alt", 0x85: "PUSH.ADR", 0x86: "NOP", 0x87: "SYSREQ.N",
    0x89: "BREAK", 0x8A: "PUSH2.C", 0x8B: "PUSH2", 0x8C: "PUSH2.S", 0x8D: "PUSH2.ADR", 0x8E: "PUSH3.C", 0x8F: "PUSH3",
    0x90: "PUSH3.S", 0x91: "PUSH3.ADR", 0x92: "PUSH4.C", 0x93: "PUSH4", 0x94: "PUSH4.S", 0x95: "PUSH4.ADR",
    0x96: "PUSH5.C", 0x97: "PUSH5", 0x98: "PUSH5.S", 0x99: "PUSH5.ADR", 0x9A: "LOAD.both", 0x9B: "LOAD.S.both",
    0x9C: "CONST", 0x9D: "CONST.S", 0x9E: "SYSREQ.D", 0x9F: "SYSREQ.ND", 0xA1: "CASETBL2",
    0xA2: "LOAD.P.pri", 0xA3: "LOAD.P.alt", 0xA4: "LOAD.P.S.pri", 0xA5: "LOAD.P.S.alt", 0xA6: "LREF.P.pri",
    0xA7: "LREF.P.alt", 0xA8: "LREF.P.S.pri", 0xA9: "LREF.P.S.alt", 0xAA: "LODB.P.I", 0xAB: "CONST.P.pri",
    0xAC: "CONST.P.alt", 0xAD: "ADDR.P.pri", 0xAE: "ADDR.P.alt", 0xAF: "STOR.P.pri", 0xB0: "STOR.P.alt",
    0xB1: "STOR.P.S.pri", 0xB2: "STOR.P.S.alt", 0xB3: "SREF.P.pri", 0xB4: "SREF.P.alt", 0xB5: "SREF.P.S.pri",
    0xB6: "SREF.P.S.alt", 0xB7: "STRB.P.I", 0xB8: "LIDX.P.B", 0xB9: "IDXADDR.P.B", 0xBA: "ALIGN.P.pri",
    0xBB: "ALIGN.P.alt", 0xBC: "PUSH.P.C", 0xBD: "PUSH.P", 0xBE: "PUSH.P.S", 0xBF: "STACK.P", 0xC0: "HEAP.P",
    0xC1: "SHL.P.C.pri", 0xC2: "SHL.P.C.alt", 0xC3: "SHR.P.C.pri", 0xC4: "SHR.P.C.alt", 0xC5: "ADD.P.C",
    0xC6: "SMUL.P.C", 0xC7: "ZERO.P", 0xC8: "ZERO.P.S", 0xC9: "EQ.P.C.pri", 0xCA: "EQ.P.C.alt", 0xCB: "INC.P",
    0xCC: "INC.P.S", 0xCD: "DEC.P", 0xCE: "DEC.P.S", 0xCF: "MOVS.P", 0xD0: "CMPS.P", 0xD1: "FILL.P", 0xD2: "HALT.P",
    0xD3: "BOUNDS.P", 0xD4: "PUSH.P.ADR",
}

NARGS = {}
for _op in (0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x10, 0x11, 0x12,
            0x13, 0x14, 0x15, 0x16, 0x18, 0x1A, 0x1C, 0x1D, 0x1E, 0x1F, 0x20, 0x26, 0x27, 0x28, 0x29, 0x2C, 0x2D,
            0x34, 0x44, 0x45, 0x46, 0x47, 0x57, 0x58, 0x5B, 0x5C, 0x69, 0x6A, 0x6D, 0x6E, 0x72, 0x73, 0x75, 0x76,
            0x77, 0x78, 0x79, 0x7B, 0x85, 0x9E):
    NARGS[_op] = 1
for _op in (0x31, 0x33, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x3B, 0x3C, 0x3D, 0x3E, 0x3F, 0x40, 0x81):
    NARGS[_op] = 1
for _op in (0x87, 0x8A, 0x8B, 0x8C, 0x8D, 0x9A, 0x9B, 0x9C, 0x9D):
    NARGS[_op] = 2
for _op in (0x8E, 0x8F, 0x90, 0x91):
    NARGS[_op] = 3
for _op in (0x92, 0x93, 0x94, 0x95):
    NARGS[_op] = 4
for _op in (0x96, 0x97, 0x98, 0x99):
    NARGS[_op] = 5
REL = {0x31, 0x33, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x3B, 0x3C, 0x3D, 0x3E, 0x3F, 0x40, 0x81}
PACKED = set(range(0xA2, 0xD5))


def sx16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def sx32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def decode(code):
    out = []
    i = 0
    n = len(code)
    while i < n:
        w = code[i]
        op = w & 0xFFFF
        start = i
        i += 1
        if op in PACKED:
            out.append((start, op, [sx16(w >> 16)], None))
            continue
        if op == 0x82:
            cnt = code[i]
            i += 1
            deflt = sx32(code[i])
            i += 1
            cases = []
            for _ in range(cnt):
                val = sx32(code[i])
                jmp = sx32(code[i + 1])
                cases.append((val, jmp))
                i += 2
            out.append((start, op, [cnt, deflt], cases))
            continue
        if op == 0xA1:
            raise ValueError("CASETBL2 at %d" % start)
        k = NARGS.get(op, 0)
        if op not in NAMES:
            raise ValueError("bad opcode %#x at word %d" % (w, start))
        args = [sx32(x) for x in code[i:i + k]]
        i += k
        out.append((start, op, args, None))
    return out


def fmt(ins, base=0):
    start, op, args, cases = ins
    name = NAMES.get(op, "op%02X" % op)
    if op in REL:
        return "%05X: %-12s -> %05X" % (start * 4 + base, name, start * 4 + base + args[0])
    if op == 0x82:
        p = start * 4 + base
        s = "%05X: CASETBL n=%d default->%05X" % (p, args[0], p + 4 + args[1])
        for k, (v, j) in enumerate(cases):
            s += " [%d->%05X]" % (v, p + 12 + 8 * k + j)
        return s
    return "%05X: %-12s %s" % (start * 4 + base, name, " ".join(str(a) for a in args))


def fnv(name):
    v = 0
    for c in name:
        v = ((v * 0x83) ^ ord(c)) & 0xFFFFFFFF
    return v


class Ins:
    __slots__ = ("op", "args", "cases", "ref", "dref", "crefs", "label", "pos")

    def __init__(self, op, args=(), label=None, ref=None, dref=None, crefs=None, cases=None):
        self.op = op
        self.args = list(args)
        self.label = label
        self.ref = ref
        self.dref = dref
        self.crefs = crefs
        self.cases = cases
        self.pos = None

    def size(self):
        if self.op is None:
            return 0
        if self.op in PACKED:
            return 1
        if self.op == 0x82:
            return 3 + 2 * len(self.crefs if self.crefs is not None else self.cases)
        return 1 + NARGS.get(self.op, 0)


OPS = {v: k for k, v in NAMES.items()}


def I(name, *args, ref=None):
    return Ins(OPS[name], args, ref=ref)


def L(name):
    return Ins(None, label=name)


class Prog:
    def __init__(self, code):
        dec = decode(code)
        self.ins = []
        at = {}
        for start, op, args, cases in dec:
            x = Ins(op, args, cases=cases)
            x.pos = start * 4
            at[start * 4] = x
            self.ins.append(x)
        for x in self.ins:
            if x.op in REL:
                t = x.pos + x.args[0]
                if t not in at:
                    raise ValueError("jump into mid-instruction at %#x" % x.pos)
                x.ref = at[t]
            elif x.op == 0x82:
                p = x.pos
                x.dref = at[p + 4 + x.args[1]]
                x.crefs = [(v, at[p + 12 + 8 * k + j]) for k, (v, j) in enumerate(x.cases)]
        self.at = at

    def find(self, pos):
        return self.at[pos]

    def index(self, x):
        for k, y in enumerate(self.ins):
            if y is x:
                return k
        raise KeyError

    def insert_before(self, x, new):
        k = self.index(x)
        self.ins[k:k] = new

    def insert_after(self, x, new):
        k = self.index(x) + 1
        self.ins[k:k] = new

    def remove(self, first, last):
        a = self.index(first)
        b = self.index(last)
        gone = self.ins[a:b + 1]
        self.ins[a:b + 1] = [L("_gone_%x" % first.pos)]
        hole = self.ins[a]
        for y in self.ins:
            for attr in ("ref", "dref"):
                if getattr(y, attr) in gone:
                    setattr(y, attr, hole)
            if y.crefs:
                y.crefs = [(v, hole if t in gone else t) for v, t in y.crefs]
        return gone

    def encode(self):
        labels = {}
        pos = 0
        for x in self.ins:
            x.pos = pos
            if x.label is not None:
                labels[x.label] = x
            pos += x.size() * 4

        def tgt(r):
            if isinstance(r, str):
                r = labels[r]
            return r.pos

        out = []
        for x in self.ins:
            if x.op is None:
                continue
            if x.op in PACKED:
                out.append((x.op | ((x.args[0] & 0xFFFF) << 16)) & 0xFFFFFFFF)
                continue
            out.append(x.op)
            if x.op in REL:
                out.append((tgt(x.ref) - x.pos) & 0xFFFFFFFF)
            elif x.op == 0x82:
                p = x.pos
                out.append(len(x.crefs))
                out.append((tgt(x.dref) - (p + 4)) & 0xFFFFFFFF)
                for k, (v, t) in enumerate(x.crefs):
                    out.append(v & 0xFFFFFFFF)
                    out.append((tgt(t) - (p + 12 + 8 * k)) & 0xFFFFFFFF)
            else:
                out.extend(a & 0xFFFFFFFF for a in x.args)
        return out


def script_add_native(S, h):
    nat = S.natives()
    if h in nat:
        return nat.index(h)
    hd = bytearray(S.header)
    end = u32(hd, 0x28)
    for f in range(0x20, 0x3C, 4):
        if u32(hd, f) >= end:
            struct.pack_into("<I", hd, f, u32(hd, f) + 8)
    for f in (0x0C, 0x10, 0x14, 0x18):
        struct.pack_into("<I", hd, f, u32(hd, f) + 8)
    hd[end:end] = struct.pack("<II", 0, h)
    S.header = bytes(hd)
    S.ins_start += 8
    S.mov_start += 8
    S.final += 8
    S.alloc += 8
    return len(nat)
