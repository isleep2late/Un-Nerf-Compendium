import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(WORK, 'tools', 'scripts'))
import amxtool

HDR = amxtool.HDR
FIELDS = amxtool.FIELDS


def fnv1_32(s):
    h = 0
    for c in s:
        h = ((h * 0x83) ^ ord(c)) & 0xFFFFFFFF
    return h


class Amx:
    def __init__(self, path):
        self.src = path
        self.orig = open(path, 'rb').read()
        u = amxtool.unpack(path)
        self.h = dict(u['header'])
        self.prefix = bytearray(u['prefix'])
        self.code = bytearray(u['image'][:u['codesize']])
        self.data = bytearray(u['image'][u['codesize']:])
        self.tail = u['tail']
        self.ncells = u['ncells']
        self.orig_code_len = len(self.code)
        self.orig_data_len = len(self.data)
        ds = self.h['defsize']
        self.natives = []
        for p in range(self.h['natives'], self.h['libraries'], ds):
            self.natives.append(struct.unpack_from('<I', self.prefix, p + 8)[0])
        self.labels = {}
        self.strings = {}

    def native(self, name):
        hv = fnv1_32(name)
        if hv in self.natives:
            return self.natives.index(hv)
        ds = self.h['defsize']
        at = self.h['libraries']
        self.prefix[at:at] = struct.pack('<QI', 0, hv)
        for f in ('libraries', 'pubvars', 'tags', 'nametable', 'overlays', 'cod', 'dat', 'hea', 'stp', 'size'):
            self.h[f] += ds
        self.natives.append(hv)
        return len(self.natives) - 1

    def string(self, s):
        if s in self.strings:
            return self.strings[s]
        cells = [ord(c) for c in s] + [0]
        need = 8 * len(cells)
        k = 0
        while k + need <= len(self.data):
            ok = all(struct.unpack_from('<q', self.data, k + 8 * j)[0] == cells[j] for j in range(len(cells)))
            if ok and (k == 0 or struct.unpack_from('<q', self.data, k - 8)[0] == 0):
                self.strings[s] = k
                return k
            k += 8
        k = len(self.data)
        self.data += b''.join(struct.pack('<q', c) for c in cells)
        self.strings[s] = k
        return k

    def append(self, text, env=None):
        env = dict(env or {})
        lines = []
        for raw in text.splitlines():
            line = raw.split(';', 1)[0].strip()
            if not line:
                continue
            for k, v in env.items():
                line = line.replace('{' + k + '}', str(v))
            parts = line.replace(',', ' ').split()
            if parts[0].lower() == 'sysreq_n' and not parts[1].lstrip('-').isdigit():
                idx = self.native(parts[1])
                line = 'sysreq_n %d %s' % (idx, parts[2])
            elif any(p.startswith('$') for p in parts):
                parts = [str(self.string(p[1:].replace('\\s', ' '))) if p.startswith('$') else p for p in parts]
                line = ' '.join(parts)
            lines.append(line)
        src = []
        for line in lines:
            parts = line.split()
            src.append(' '.join(('@0x%X' % self.labels[p[1:]]) if p.startswith('@') and p[1:] in self.labels else p for p in parts))
        ops = amxtool.load_opcodes()
        base = len(self.code)
        blob, labels = amxtool.assemble('\n'.join(src), base, ops)
        self.code += blob
        for k, v in labels.items():
            if k in self.labels:
                raise ValueError('duplicate label ' + k)
            self.labels[k] = v
        return labels

    def cell(self, addr):
        return struct.unpack_from('<q', self.code, addr)[0]

    def expect(self, addr, opname, operand=None):
        ops = amxtool.load_opcodes()
        op = struct.unpack_from('<Q', self.code, addr)[0]
        if op & 0xFFFFFFFF != ops[opname]:
            raise ValueError('at 0x%X expected %s, found opcode %d' % (addr, opname, op & 0xFFFFFFFF))
        if operand is not None:
            v = self.cell(addr + 8)
            if v != operand:
                raise ValueError('at 0x%X expected operand %d, found %d' % (addr, operand, v))

    def retarget(self, insn_addr, target):
        if isinstance(target, str):
            target = self.labels[target]
        old = self.cell(insn_addr + 8)
        struct.pack_into('<q', self.code, insn_addr + 8, target - insn_addr)
        return insn_addr + old

    def build(self):
        h = dict(self.h)
        old_mem = self.orig_code_len + self.orig_data_len
        code = bytes(self.code)
        data = bytes(self.data)
        image = code + data
        if self.ncells * 8 != old_mem:
            raise ValueError('source stream does not cover the whole image')
        ncells = len(image) // 8
        h['dat'] = h['cod'] + len(code)
        grow = len(image) - old_mem
        h['hea'] += grow
        h['stp'] += grow
        stream = amxtool.compact(image, ncells)
        h['size'] = h['cod'] + len(stream)
        prefix = bytearray(self.prefix)
        HDR.pack_into(prefix, 0, *[h[f] for f in FIELDS])
        return bytes(prefix) + stream + self.tail

    def write(self, dst):
        out = self.build()
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(out)
        back = amxtool.unpack(dst)
        img = back['image']
        exp = bytes(self.code) + bytes(self.data)
        if img[:len(exp)] != exp or any(img[len(exp):]):
            raise ValueError('re-read mismatch for ' + dst)
        return hashlib.sha1(out).hexdigest()
