#!/usr/bin/env python3
"""check_sm83.py: minimal SM83 (Game Boy CPU) instruction interpreter for check_livegen.py.

Runs the linked livegen.asm code (build/gb-sm83/livegen_link.gb) on the host, on a flat 64 KB memory with no
hardware, no game and no ROM: only the CPU instructions of LG_Generate. It exists so the asm itself, not only its
Python step model, is compared with livegen.c. It also records every memory write outside livegen's own WRAM
section and the stack, every read outside the code, the table, the request and that WRAM, the deepest stack use
and an approximate cycle count (DMG T-cycles at normal speed).
"""
import re

FZ, FN, FH, FC = 0x80, 0x40, 0x20, 0x10


class Fault(Exception):
    pass


def load_sym(path):
    sym = {}
    for line in open(path):
        m = re.match(r"([0-9a-f]{2}):([0-9a-f]{4}) (\S+)", line)
        if m:
            sym[m.group(3)] = int(m.group(2), 16)
    return sym


class CPU:
    def __init__(self, rom, sym):
        self.mem = bytearray(0x10000)
        self.mem[0:len(rom)] = rom[:0x8000]
        self.sym = sym
        self.wram_lo, self.wram_hi = sym["wLGOut"], sym["wLGEnd"]
        self.code_end = max(a for k, a in sym.items() if 0x4000 <= a < 0x8000) + 0x80   # last label + slack

    def run_generate(self, table, req, tab_addr=0x5400, req_addr=0xD000, max_steps=40_000_000):
        mem = self.mem
        code_end = self.code_end
        assert tab_addr >= code_end and tab_addr + len(table) <= 0x8000
        mem[tab_addr:tab_addr + len(table)] = table
        for i in range(tab_addr + len(table), 0x8000):
            mem[i] = 0xFF
        mem[req_addr:req_addr + len(req)] = req
        for i in range(self.wram_lo, self.wram_hi):
            mem[i] = 0xA5          # poison: livegen must not depend on WRAM contents left by the game
        sp0 = 0xDFF0
        self.sp = sp0 - 2
        mem[self.sp] = 0x00        # return address $0000 = end marker
        mem[self.sp + 1] = 0x00
        self.pc = self.sym["LG_Generate"]
        self.r = [0] * 8           # b c d e h l f a  (index 6 = (hl) placeholder in decoding; f kept separately)
        self.f = 0
        self.a = 0
        self.r[4], self.r[5] = tab_addr >> 8, tab_addr & 0xFF
        self.r[2], self.r[3] = req_addr >> 8, req_addr & 0xFF
        self.bad_w, self.bad_r = set(), set()
        self.minsp = self.sp
        self.cycles = 0
        self.ok_r = [(0, code_end), (tab_addr, tab_addr + len(table)), (req_addr, req_addr + 36),
                     (self.wram_lo, self.wram_hi), (0xD100, 0xE000)]
        self.ok_w = [(self.wram_lo, self.wram_hi), (0xD100, 0xE000)]
        req_before = bytes(mem[req_addr:req_addr + 36])
        steps = 0
        while True:
            if self.pc == 0 and self.sp == sp0:
                break
            self.step()
            steps += 1
            if steps > max_steps:
                raise Fault("step limit")
        if bytes(mem[req_addr:req_addr + 36]) != req_before:
            self.bad_w.add("request modified")
        a = self.a
        n = a if a < 0x80 else (a - 256)
        return n, bytes(mem[self.wram_lo:self.wram_lo + 240]), steps

    # ---- memory ----
    def rd(self, addr):
        addr &= 0xFFFF
        for lo, hi in self.ok_r:
            if lo <= addr < hi:
                break
        else:
            self.bad_r.add(addr)
        return self.mem[addr]

    def wr(self, addr, v):
        addr &= 0xFFFF
        for lo, hi in self.ok_w:
            if lo <= addr < hi:
                break
        else:
            self.bad_w.add(addr)
            if addr < 0x8000:
                return
        self.mem[addr] = v & 0xFF

    def fetch(self):
        v = self.mem[self.pc]
        self.pc = (self.pc + 1) & 0xFFFF
        return v

    def fetch16(self):
        lo = self.fetch()
        return lo | (self.fetch() << 8)

    # ---- registers: index 0 b,1 c,2 d,3 e,4 h,5 l,6 (hl),7 a ----
    def get(self, i):
        if i == 7:
            return self.a
        if i == 6:
            return self.rd((self.r[4] << 8) | self.r[5])
        return self.r[i]

    def put(self, i, v):
        v &= 0xFF
        if i == 7:
            self.a = v
        elif i == 6:
            self.wr((self.r[4] << 8) | self.r[5], v)
        else:
            self.r[i] = v

    def rp(self, i):  # bc de hl sp
        if i == 3:
            return self.sp
        return (self.r[2 * i] << 8) | self.r[2 * i + 1]

    def setrp(self, i, v):
        v &= 0xFFFF
        if i == 3:
            self.sp = v
            self.minsp = min(self.minsp, v)
        else:
            self.r[2 * i], self.r[2 * i + 1] = v >> 8, v & 0xFF

    def push(self, v):
        self.sp = (self.sp - 2) & 0xFFFF
        self.minsp = min(self.minsp, self.sp)
        self.wr(self.sp, v & 0xFF)
        self.wr(self.sp + 1, v >> 8)

    def pop(self):
        v = self.rd(self.sp) | (self.rd(self.sp + 1) << 8)
        self.sp = (self.sp + 2) & 0xFFFF
        return v

    def cond(self, c):
        f = self.f
        return [not f & FZ, bool(f & FZ), not f & FC, bool(f & FC)][c]

    def alu(self, op, v):
        a, f = self.a, self.f
        if op == 0 or op == 1:  # add adc
            c = 1 if (op == 1 and f & FC) else 0
            r = a + v + c
            f = (FZ if r & 0xFF == 0 else 0) | (FH if (a & 15) + (v & 15) + c > 15 else 0) | (FC if r > 255 else 0)
            self.a = r & 0xFF
        elif op == 2 or op == 3 or op == 7:  # sub sbc cp
            c = 1 if (op == 3 and f & FC) else 0
            r = a - v - c
            f = FN | (FZ if r & 0xFF == 0 else 0) | (FH if (a & 15) - (v & 15) - c < 0 else 0) | (FC if r < 0 else 0)
            if op != 7:
                self.a = r & 0xFF
        elif op == 4:
            self.a = a & v
            f = (FZ if self.a == 0 else 0) | FH
        elif op == 5:
            self.a = a ^ v
            f = FZ if self.a == 0 else 0
        elif op == 6:
            self.a = a | v
            f = FZ if self.a == 0 else 0
        self.f = f

    def cb(self):
        op = self.fetch()
        i = op & 7
        x = op >> 6
        y = (op >> 3) & 7
        self.cycles += 16 if i == 6 else 8
        v = self.get(i)
        if x == 0:
            c = self.f & FC
            if y == 0:
                r = ((v << 1) | (v >> 7)) & 0xFF; nc = v >> 7
            elif y == 1:
                r = ((v >> 1) | (v << 7)) & 0xFF; nc = v & 1
            elif y == 2:
                r = ((v << 1) | (1 if c else 0)) & 0xFF; nc = v >> 7
            elif y == 3:
                r = (v >> 1) | (0x80 if c else 0); nc = v & 1
            elif y == 4:
                r = (v << 1) & 0xFF; nc = v >> 7
            elif y == 5:
                r = (v >> 1) | (v & 0x80); nc = v & 1
            elif y == 6:
                r = ((v << 4) | (v >> 4)) & 0xFF; nc = 0
            else:
                r = v >> 1; nc = v & 1
            self.put(i, r)
            self.f = (FZ if r == 0 else 0) | (FC if nc else 0)
        elif x == 1:
            self.f = (self.f & FC) | FH | (0 if (v >> y) & 1 else FZ)
        elif x == 2:
            self.put(i, v & ~(1 << y))
        else:
            self.put(i, v | (1 << y))

    def step(self):
        op = self.fetch()
        x, y, z = op >> 6, (op >> 3) & 7, op & 7
        if x == 1:
            if op == 0x76:
                raise Fault("halt")
            self.put(y, self.get(z))
            self.cycles += 8 if (y == 6 or z == 6) else 4
            return
        if x == 2:
            self.alu(y, self.get(z))
            self.cycles += 8 if z == 6 else 4
            return
        if x == 0:
            if z == 0:
                if op == 0x00:
                    self.cycles += 4
                elif op == 0x08:
                    a = self.fetch16(); self.wr(a, self.sp & 0xFF); self.wr(a + 1, self.sp >> 8); self.cycles += 20
                elif op == 0x10:
                    raise Fault("stop")
                else:
                    e = self.fetch()
                    e = e - 256 if e > 127 else e
                    if op == 0x18 or self.cond(y - 4):
                        self.pc = (self.pc + e) & 0xFFFF; self.cycles += 12
                    else:
                        self.cycles += 8
                return
            if z == 1:
                p = y >> 1
                if y & 1 == 0:
                    self.setrp(p, self.fetch16()); self.cycles += 12
                else:
                    hl = self.rp(2); v = self.rp(p); r = hl + v
                    self.f = (self.f & FZ) | (FH if (hl & 0xFFF) + (v & 0xFFF) > 0xFFF else 0) | (FC if r > 0xFFFF else 0)
                    self.setrp(2, r); self.cycles += 8
                return
            if z == 2:
                p = y >> 1
                if p < 2:
                    addr = self.rp(p)
                else:
                    addr = self.rp(2)
                    self.setrp(2, addr + (1 if p == 2 else -1))
                if y & 1 == 0:
                    self.wr(addr, self.a)
                else:
                    self.a = self.rd(addr)
                self.cycles += 8
                return
            if z == 3:
                p = y >> 1
                self.setrp(p, self.rp(p) + (1 if y & 1 == 0 else -1)); self.cycles += 8
                return
            if z == 4 or z == 5:
                v = self.get(y)
                if z == 4:
                    r = (v + 1) & 0xFF
                    self.f = (self.f & FC) | (FZ if r == 0 else 0) | (FH if v & 15 == 15 else 0)
                else:
                    r = (v - 1) & 0xFF
                    self.f = (self.f & FC) | FN | (FZ if r == 0 else 0) | (FH if v & 15 == 0 else 0)
                self.put(y, r); self.cycles += 12 if y == 6 else 4
                return
            if z == 6:
                self.put(y, self.fetch()); self.cycles += 12 if y == 6 else 8
                return
            # z == 7
            a, c = self.a, self.f & FC
            self.cycles += 4
            if y == 0:
                self.a = ((a << 1) | (a >> 7)) & 0xFF; self.f = FC if a & 0x80 else 0
            elif y == 1:
                self.a = ((a >> 1) | (a << 7)) & 0xFF; self.f = FC if a & 1 else 0
            elif y == 2:
                self.a = ((a << 1) | (1 if c else 0)) & 0xFF; self.f = FC if a & 0x80 else 0
            elif y == 3:
                self.a = (a >> 1) | (0x80 if c else 0); self.f = FC if a & 1 else 0
            elif y == 4:
                raise Fault("daa not modelled")
            elif y == 5:
                self.a = a ^ 0xFF; self.f |= FN | FH
            elif y == 6:
                self.f = (self.f & FZ) | FC
            else:
                self.f = (self.f & FZ) | (0 if c else FC)
            return
        # x == 3
        if z == 0:
            if y < 4:
                if self.cond(y):
                    self.pc = self.pop(); self.cycles += 20
                else:
                    self.cycles += 8
            elif y == 4:
                self.wr(0xFF00 + self.fetch(), self.a); self.cycles += 12
            elif y == 6:
                self.a = self.rd(0xFF00 + self.fetch()); self.cycles += 12
            else:
                raise Fault("sp arithmetic %02x" % op)
            return
        if z == 1:
            if y & 1 == 0:
                v = self.pop()
                p = y >> 1
                if p == 3:
                    self.a, self.f = v >> 8, v & 0xF0
                else:
                    self.setrp(p, v)
                self.cycles += 12
            elif y == 1:
                self.pc = self.pop(); self.cycles += 16
            elif y == 5:
                self.pc = self.rp(2); self.cycles += 4
            else:
                raise Fault("op %02x" % op)
            return
        if z == 2:
            if y < 4:
                a = self.fetch16()
                if self.cond(y):
                    self.pc = a; self.cycles += 16
                else:
                    self.cycles += 12
            elif y == 5:
                self.wr(self.fetch16(), self.a); self.cycles += 16
            elif y == 7:
                self.a = self.rd(self.fetch16()); self.cycles += 16
            elif y == 4:
                self.wr(0xFF00 + self.r[1], self.a); self.cycles += 8
            else:
                self.a = self.rd(0xFF00 + self.r[1]); self.cycles += 8
            return
        if z == 3:
            if op == 0xC3:
                self.pc = self.fetch16(); self.cycles += 16
            elif op == 0xCB:
                self.cb()
            else:
                raise Fault("op %02x (di/ei or invalid)" % op)
            return
        if z == 4:
            a = self.fetch16()
            if y < 4 and self.cond(y):
                self.push(self.pc); self.pc = a; self.cycles += 24
            elif y < 4:
                self.cycles += 12
            else:
                raise Fault("op %02x" % op)
            return
        if z == 5:
            if y & 1 == 0:
                p = y >> 1
                self.push((self.a << 8) | self.f if p == 3 else self.rp(p)); self.cycles += 16
            elif y == 1:
                a = self.fetch16(); self.push(self.pc); self.pc = a; self.cycles += 24
            else:
                raise Fault("op %02x" % op)
            return
        if z == 6:
            self.alu(y, self.fetch()); self.cycles += 8
            return
        raise Fault("rst %02x" % op)
