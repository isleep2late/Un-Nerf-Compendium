import sys, os, subprocess, tempfile, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def bl_target(data, ram, addr):
    o = addr - ram
    h1, h2 = struct.unpack_from('<HH', data, o)
    assert (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800, hex(addr)
    off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
    if off & 0x400000:
        off -= 0x800000
    return addr + 4 + off


def imm8(data, ram, addr):
    return data[addr - ram]


def build(data, ram, A, B):
    load = A
    exp = A + 0x1C
    read_narc = bl_target(data, ram, A + 0x14)
    narc_id = imm8(data, ram, A + 0x10)
    heap_alloc = bl_target(data, ram, exp + 0x1C)
    heap_free = bl_target(data, ram, exp + 0x30)
    heap_id = imm8(data, ram, exp + 0x18)
    get_attr = bl_target(data, ram, B + 0x06)
    attr = imm8(data, ram, B + 0x02)
    o = A - ram
    expect = {A + 0x06: 0x2D08, exp + 0x0E: 0x2D65, exp + 0x16: 0x2165, exp + 0x1A: 0x0089, B + 0x1E: 0x2965}
    for a, v in expect.items():
        got = struct.unpack_from('<H', data, a - ram)[0]
        assert got == v, (hex(a), hex(got), hex(v))
    assert narc_id == 3 and heap_id == 0 and attr == 21, (narc_id, heap_id, attr)
    src = f"""
.syntax unified
.thumb
.section .ta, "ax"
.global caps_exp
caps_exp:
    push {{r4, r5, lr}}
    adds r5, r1, #0
    bl caps_alloc_load
    lsls r1, r5, #2
    ldr r5, [r0, r1]
    bl {heap_free:#x}
    adds r0, r5, #0
    pop {{r4, r5, pc}}
.balign 4
caps_alloc_load:
    push {{r4, r5, lr}}
    adds r5, r0, #0
    movs r0, #{heap_id}
    movs r1, #0x81
    lsls r1, r1, #3
    bl {heap_alloc:#x}
    adds r4, r0, #0
    adds r1, r0, #0
    adds r0, r5, #0
    bl {load:#x}
    adds r0, r4, #0
    pop {{r4, r5, pc}}
.section .tb, "ax"
caps_level:
    push {{r4, r5, r6, lr}}
    adds r4, r2, #0
    movs r1, #{attr}
    bl {get_attr:#x}
    bl caps_alloc_load
    adds r6, r0, #0
    movs r5, #1
1:
    lsls r0, r5, #2
    ldr r0, [r6, r0]
    cmp r0, r4
    bhi 2f
    adds r5, #1
    cmp r5, #0xFF
    ble 1b
2:
    subs r5, #1
    adds r0, r6, #0
    bl {heap_free:#x}
    adds r0, r5, #0
    pop {{r4, r5, r6, pc}}
"""
    td = tempfile.mkdtemp()
    s = os.path.join(td, 'g.s')
    open(s, 'w').write(src)
    obj = os.path.join(td, 'g.o')
    elf = os.path.join(td, 'g.elf')
    subprocess.run(['arm-none-eabi-as', '-mcpu=arm946e-s', '-mthumb', s, '-o', obj], check=True)
    lds = os.path.join(td, 'g.ld')
    open(lds, 'w').write(f"SECTIONS {{ .ta {exp:#x} : {{ *(.ta) }} .tb {B:#x} : {{ *(.tb) }} }}\n")
    subprocess.run(['arm-none-eabi-ld', '-T', lds, obj, '-o', elf], check=True)
    ta = os.path.join(td, 'ta.bin')
    tb = os.path.join(td, 'tb.bin')
    subprocess.run(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.ta', elf, ta], check=True)
    subprocess.run(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.tb', elf, tb], check=True)
    a = open(ta, 'rb').read()
    b = open(tb, 'rb').read()
    assert len(a) <= 0x38 and len(b) <= 0x30, (len(a), len(b))
    a = a + b'\xc0\x46' * ((0x38 - len(a)) // 2)
    b = b + b'\xc0\x46' * ((0x30 - len(b)) // 2)
    return bytes(data[exp - ram:exp - ram + 0x38]), a, bytes(data[B - ram:B - ram + 0x30]), b, dict(read_narc=read_narc, heap_alloc=heap_alloc, heap_free=heap_free, get_attr=get_attr)
