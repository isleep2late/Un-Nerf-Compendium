import os, sys, struct, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "exclusives-gen5"))
from nds import Rom
from exclusives5 import ov_read
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_MEM_FETCH_UNMAPPED, UC_HOOK_CODE
from unicorn.arm_const import *
rom = Rom(sys.argv[1]); rep = json.load(open(sys.argv[2]))["native"]
ov = rep["overlay"]; raw, base = ov_read(rom, ov)
C = int(rep["callback"], 16)
create, cpkm = int(rep["create"], 16), int(rep["create_pkm"], 16)
STK, HEAP = 0x03100000, 0x02E00000
def run(state, offer, party_bytes):
    mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    lo = base & ~0xFFF; hi = (base + len(raw) + 0xFFF) & ~0xFFF
    mu.mem_map(lo, hi - lo); mu.mem_write(base, bytes(raw))
    mu.mem_map(HEAP, 0x100000); mu.mem_map(STK - 0x10000, 0x20000)
    work, st, party, inp, trade, offd = HEAP, HEAP + 0x100, HEAP + 0x200, HEAP + 0x400, HEAP + 0x500, HEAP + 0x700
    mu.mem_write(work, struct.pack("<III", 0x111, 0x222, 0x333) + bytes([offer, 2, 0, 0]) + struct.pack("<I", inp) + b"\0" * 0x60)
    mu.mem_write(st, struct.pack("<I", state))
    mu.mem_write(party, party_bytes)
    mu.mem_write(trade, b"\xee" * 220)
    mu.mem_write(inp, struct.pack("<IIIII", 0, 0, offd, trade, 0x444))
    calls = []
    mu.mem_map(0x02000000, 0x100000); mu.mem_write(0x02000000, b"\x70\x47" * 0x80000)
    def unm(uc, addr, size, data):
        r = [uc.reg_read(x) for x in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]
        calls.append((hex(addr), [hex(x) for x in r]))
        uc.reg_write(UC_ARM_REG_R0, party if (r[0] == 0x333 and r[1] == 2) else 0)
    def code(uc, addr, size, data):
        if addr in (create, cpkm):
            r = [uc.reg_read(x) for x in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2)]
            calls.append(("create" if addr == create else "create_pkm", [hex(x) for x in r]))
            uc.reg_write(UC_ARM_REG_R0, inp)
            uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))
    mu.hook_add(UC_HOOK_CODE, unm, begin=0x02000000, end=0x020FFFFF)
    mu.hook_add(UC_HOOK_CODE, code, begin=create, end=create)
    mu.hook_add(UC_HOOK_CODE, code, begin=cpkm, end=cpkm)
    from unicorn import UC_HOOK_MEM_READ_UNMAPPED
    def bad(uc, access, addr, size, value, data):
        print("BADREAD", hex(addr), "pc", hex(uc.reg_read(UC_ARM_REG_PC)), calls[-3:]); return False
    mu.hook_add(UC_HOOK_MEM_READ_UNMAPPED, bad)
    mu.reg_write(UC_ARM_REG_SP, STK); mu.reg_write(UC_ARM_REG_LR, 0x0DEAD001)
    mu.reg_write(UC_ARM_REG_R0, 0x555); mu.reg_write(UC_ARM_REG_R1, st); mu.reg_write(UC_ARM_REG_R2, work)
    mu.emu_start(C | 1, 0x0DEAD000, count=5000)
    return (struct.unpack("<I", mu.mem_read(st, 4))[0], mu.reg_read(UC_ARM_REG_R0), bytes(mu.mem_read(trade, 220)),
            [c for c in calls if c[0] not in ("0xdead000",)])
pk = bytes(range(220))
res = {}
for name, state, offer in (("self0", 0, 0x98), ("npc0", 0, 0x18), ("self2", 2, 0x98), ("npc2", 2, 0x18), ("evo3", 3, 0x98)):
    s, r0, tr, calls = run(state, offer, pk)
    res[name] = (s, r0, tr == pk, tr == b"\xee" * 220, [c[0] for c in calls])
    print(name, "state->", s, "ret", r0, "copied", tr == pk, "untouched", tr == b"\xee" * 220, calls)
ok = (res["self0"][0] == 1 and res["self0"][2] and "create_pkm" not in res["self0"][4]
      and res["npc0"][0] == 1 and "create_pkm" in res["npc0"][4] and res["npc0"][3]
      and res["self2"][0] == 3 and res["self2"][1] == 0 and res["npc2"][0] == 4 and res["evo3"][0] == 4)
print("PASS" if ok else "FAIL")
