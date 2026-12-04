"""H1 part 2: lane R8a's wide-number display fix inside LEVEL255, for the Gen 3 hacks. UNTESTED DRAFT.

ConvertIntToDecimalStringN prints a field of n digits; when the value has more digits than n the retail code wrote
'?' as the first digit (stats/HP of 1000+, experience of 10,000,000+). R8a's fix: the field grows to the value's
own number of digits.

- agbcc builds (every FireRed-based hack, and the Emerald hacks built with agbcc: Inclement, Scorched Silver,
  Super MarioMon): R8a's own three sites, found by the retail code shape at function+0x0A
  (lsls r3,#24 ; ldr r0,=sPowersOfTen ; lsrs r3,#22 ; subs r3,#4 ; adds r3,r0 ; ldr r0,[r3]): the 60-byte helper
  r8a_width in the LEVEL255 cave, `bl _call_via_r0` in place of the table read, the literal -> helper|1.
- modern-gcc builds (Heart & Soul, Lazarus, Seaglass, SoulGold GBA, Elite Redux): the register use differs per
  build, so the function is replaced as a whole: a 16-byte ARM long-jump stub at its entry (bx pc ; ldr ip,=new ;
  bx ip) to a C copy of the same function (same modes, the hack's own spacer byte, '?' for a digit > 9) that first
  grows n to the value's digit count. It is placed in the LEVEL255 cave.
"""
import os
import struct
import subprocess
import tempfile

import thumb
from caps_hack import site, HackError

GBA = 0x08000000
POW10 = struct.pack("<10I", *[10 ** i for i in range(10)])

R8A_HELPER = r"""
	.syntax unified
	.thumb
	.text
	.global r8a_width
	.thumb_func
r8a_width:                  @ r3 = n << 24, r6 = value (s32); returns r0 = 10^(max(n, digits(value)) - 1)
	push {r1, r2}
	lsrs r3, r3, #24
	adr r2, r8a_pow10
1:	cmp r3, #10
	bhs 2f
	lsls r1, r3, #2
	ldr r1, [r2, r1]
	cmp r6, r1
	blt 2f
	adds r3, r3, #1
	b 1b
2:	subs r3, r3, #1
	lsls r3, r3, #2
	ldr r0, [r2, r3]
	pop {r1, r2}
	bx lr
	.align 2
r8a_pow10:
	.word 1, 10, 100, 1000, 10000, 100000, 1000000, 10000000, 100000000, 1000000000
"""

C_SRC = r"""
typedef unsigned char u8; typedef signed int s32; typedef unsigned int u32; typedef unsigned short u16;
static const s32 P[10] = {1, 10, 100, 1000, 10000, 100000, 1000000, 10000000, 100000000, 1000000000};
static s32 sdiv(s32 a, s32 b)
{
    u32 ua = a < 0 ? -(u32)a : (u32)a, ub = b < 0 ? -(u32)b : (u32)b, q = 0, r = 0;
    int i;
    for (i = 31; i >= 0; i--) {
        r = (r << 1) | ((ua >> i) & 1);
        if (r >= ub) { r -= ub; q |= 1u << i; }
    }
    return ((a < 0) != (b < 0)) ? -(s32)q : (s32)q;
}
u8 *h1_cids(u8 *dest, s32 value, u32 mode, u32 n)
{
    s32 pw;
    int state = 0;
    n &= 0xFF;
    if (value > 0)
        while (n < 10 && value >= P[n])
            n++;
    pw = P[n - 1];
    if ((mode & 0xFF) == 1) state = 2;
    if ((mode & 0xFF) == 2) state = 1;
    for (; pw > 0; pw = sdiv(pw, 10)) {
        u16 digit = (u16)sdiv(value, pw);
        s32 temp = value - pw * digit;
        if (state == 1) {
            *dest++ = digit <= 9 ? 0xA1 + digit : 0xAC;
        } else if (digit != 0 || pw == 1) {
            state = 1;
            *dest++ = digit <= 9 ? 0xA1 + digit : 0xAC;
        } else if (state == 2) {
            *dest++ = SPACER;
        }
        value = temp;
    }
    *dest = 0xFF;
    return dest;
}
"""


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise HackError("%s: %s" % (cmd[0], r.stderr[-400:]))


def asm_blob(src, base, entry="0"):
    d = tempfile.mkdtemp(dir=os.environ.get("TMPDIR", "/tmp"))
    try:
        open(os.path.join(d, "a.s"), "w").write(src)
        run(["arm-none-eabi-as", "-mthumb", "-mcpu=arm7tdmi", os.path.join(d, "a.s"), "-o", os.path.join(d, "a.o")])
        run(["arm-none-eabi-ld", "-Ttext=0x%08X" % base, "-e", entry, "-o", os.path.join(d, "a.elf"), os.path.join(d, "a.o")])
        run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".text", os.path.join(d, "a.elf"), os.path.join(d, "a.bin")])
        return open(os.path.join(d, "a.bin"), "rb").read()
    finally:
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
        os.rmdir(d)


def c_blob(base, spacer):
    d = tempfile.mkdtemp(dir=os.environ.get("TMPDIR", "/tmp"))
    try:
        open(os.path.join(d, "c.c"), "w").write(C_SRC)
        run(["arm-none-eabi-gcc", "-mthumb", "-mcpu=arm7tdmi", "-mthumb-interwork", "-O2", "-ffreestanding", "-fno-builtin",
             "-nostdlib", "-DSPACER=0x%X" % spacer, "-c", os.path.join(d, "c.c"), "-o", os.path.join(d, "c.o")])
        run(["arm-none-eabi-ld", "-Ttext=0x%08X" % base, "-e", "h1_cids", "-o", os.path.join(d, "c.elf"), os.path.join(d, "c.o")])
        run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".text", "-j", ".rodata", os.path.join(d, "c.elf"), os.path.join(d, "c.bin")])
        sy = subprocess.run(["arm-none-eabi-nm", os.path.join(d, "c.elf")], capture_output=True, text=True).stdout
        ent = [int(l.split()[0], 16) for l in sy.splitlines() if l.endswith(" h1_cids")][0]
        dump = subprocess.run(["arm-none-eabi-objdump", "-d", os.path.join(d, "c.elf")], capture_output=True, text=True).stdout
        for bad in ("blx", "\tbl\t"):
            if bad in dump and bad == "blx":
                raise HackError("replacement uses blx (not ARMv4T)")
        return open(os.path.join(d, "c.bin"), "rb").read(), ent
    finally:
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
        os.rmdir(d)


AGBCC_SHAPE = [0x061B, None, 0x0D9B, 0x3B04, 0x181B, 0x6818]


def locate(h, rom):
    """ConvertIntToDecimalStringN in the hack: FireRed family by the retail masked signature, Emerald family by refsym;
    either way checked on its code shape (n - 1 index into a 10-entry powers-of-ten table)."""
    import scan
    import sigs
    if h["base"] == "fr":
        import frfam
        g, clean, funcs, syms, lv, ev = frfam.retail("fr")
        f = [x for x in funcs if x["name"] == "ConvertIntToDecimalStringN"][0]
        b, m = sigs.func_mask(clean, f)
        hits = sigs.find_masked(rom, b, m)
        if len(hits) != 1:
            raise HackError("ConvertIntToDecimalStringN: %d signature hits" % len(hits))
        F = hits[0]
        cv = syms["_call_via_r0"] - GBA
        if rom[cv:cv + 4] != bytes.fromhex("0047c046"):
            raise HackError("_call_via_r0 not at the retail address")
        return F, "agbcc", cv, "FireRed retail masked signature"
    rs = scan.refsym(h)
    s = scan.sym_off(rs, "ConvertIntToDecimalStringN")
    if not s:
        raise HackError("ConvertIntToDecimalStringN: no refsym address")
    F = s[0]
    got = list(struct.unpack_from("<6H", rom, F + 0x0A))
    if all(w is None or w == x for w, x in zip(AGBCC_SHAPE, got)) and (got[1] & 0xFF00) == 0x4800:
        c = scan.sym_off(rs, "_call_via_r0")
        if not c or rom[c[0]:c[0] + 4] != bytes.fromhex("0047c046"):
            seq = bytes.fromhex("0047")
            hits, i = [], rom.find(seq, max(0, F - 0x3FF000))
            while i != -1 and i < F + 0x3FF000:
                if i % 2 == 0:
                    hits.append(i)
                    break
                i = rom.find(seq, i + 1)
            if not hits:
                raise HackError("_call_via_r0 not found")
            return F, "agbcc", hits[0], "refsym + agbcc shape; no _call_via_r0 in BL range: the first bx r0 halfword (0x4700) within BL range serves as the veneer (lane R1)"
        return F, "agbcc", c[0], "refsym + agbcc shape"
    # modern: lsls r3,r3,#24 ; lsrs r3,r3,#22 ; subs r3,#4 within the first 0x20 bytes, and an LDR of the table
    hw = [thumb.hw(rom, F + q) for q in range(0, 0x24, 2)]
    if not (0x061B in hw and 0x0D9B in hw and 0x3B04 in hw and (thumb.hw(rom, F) & 0xFF00) == 0xB500):
        raise HackError("ConvertIntToDecimalStringN: modern shape not matched")
    tab = None
    for q in range(F, F + 0x24, 2):
        L = thumb.ldr_lit(rom, q)
        if L:
            v = struct.unpack_from("<I", rom, L[1])[0] - GBA
            if 0 <= v < len(rom) - 40 and rom[v:v + 40] == POW10:
                tab = v
    if tab is None:
        raise HackError("ConvertIntToDecimalStringN: powers-of-ten table not loaded")
    return F, "modern", None, "refsym + modern shape (n - 1 index into the powers-of-ten table)"


def spacer_of(rom, F, kind):
    """the byte the original writes for a leading blank in right-align mode."""
    if kind == "agbcc" and thumb.hw(rom, F + 0x7C) == 0x7022:  # FireRed: strb r2 (the digit, 0) = CHAR_SPACE
        return 0x00
    for q in range(F, F + 0x180, 2):
        m = thumb.movs_imm(thumb.hw(rom, q))
        if m and m[1] == 0x77:
            return 0x77
    return 0x00


def width_sites(h, rom, others, base_cave, used, find_cave):
    """the R8a sites for this hack. base_cave: the LEVEL255 cave (or None), used: bytes already taken there."""
    F, kind, cv, how = locate(h, rom)
    if base_cave is not None:
        at = base_cave + ((used + 0x3F) & ~0x3F) + 0x40
    else:
        c = find_cave([rom] + others, 0x400)
        if c is None:
            raise HackError("no free cave for the width helper")
        at = c
    notes = ["R8a width fix: ConvertIntToDecimalStringN at 0x%08X (%s), %s build" % (GBA + F, how, kind)]
    if kind == "agbcc":
        blob = asm_blob(R8A_HELPER, GBA + at)
        if set(rom[at:at + len(blob)]) != {0xFF} or any(set(o[at:at + len(blob)]) != {0xFF} for o in others):
            raise HackError("R8a helper slot not free")
        got = list(struct.unpack_from("<6H", rom, F + 0x0A))
        lit = ((F + 0x0C + 4) & ~3) + (got[1] & 0xFF) * 4
        call = F + 0x0E
        off = cv - (call + 4)
        if not -0x400000 <= off < 0x400000:
            raise HackError("_call_via_r0 out of BL range")
        off >>= 1
        bl = struct.pack("<HH", 0xF000 | ((off >> 11) & 0x7FF), 0xF800 | (off & 0x7FF))
        return [site(at, rom[at:at + len(blob)], blob, "LEVEL255", "R8a: field-width helper r8a_width (LEVEL255 cave)", "R8a width"),
                site(call, rom[call:call + 8], bl + b"\xc0\x46\xc0\x46", "LEVEL255",
                     "R8a: ConvertIntToDecimalStringN takes its largest power of ten from r8a_width (bl _call_via_r0)", "R8a width:agbcc shape"),
                site(lit, rom[lit:lit + 4], struct.pack("<I", GBA + at + 1), "LEVEL255",
                     "R8a: ConvertIntToDecimalStringN literal sPowersOfTen -> r8a_width|1", "R8a width:agbcc shape")], notes, at + len(blob)
    sp = spacer_of(rom, F, kind)
    blob, ent = c_blob(GBA + at, sp)
    if set(rom[at:at + len(blob)]) != {0xFF} or any(set(o[at:at + len(blob)]) != {0xFF} for o in others):
        raise HackError("width replacement slot not free")
    # entry stub: (nop if F % 4 == 2) ; bx pc ; nop ; [ARM] ldr ip,[pc,#-4] ; bx ip ; .word ent|1
    pre = b"" if F % 4 == 0 else b"\xc0\x46"
    # ARM 'ldr ip,[pc,#0]' at X reads X+8, the word after 'bx ip'
    stub = pre + bytes.fromhex("7847c046") + struct.pack("<II", 0xE59FC000, 0xE12FFF1C) + struct.pack("<I", ent | 1)
    notes.append("R8a width fix (modern build): ConvertIntToDecimalStringN replaced by a C copy at 0x%08X (spacer 0x%02X), "
                 "entry stub %d bytes" % (ent, sp, len(stub)))
    return [site(at, rom[at:at + len(blob)], blob, "LEVEL255", "R8a: ConvertIntToDecimalStringN copy that grows the field (LEVEL255 cave)", "R8a width"),
            site(F, rom[F:F + len(stub)], stub, "LEVEL255", "R8a: ConvertIntToDecimalStringN entry -> the copy (ARM long jump via ip)",
                 "R8a width:modern shape")], notes, at + len(blob)
