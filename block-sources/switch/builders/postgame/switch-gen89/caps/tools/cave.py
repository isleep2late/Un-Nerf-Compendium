GROW_CAVE = """
cmp w8, #0xff
mov w9, #0xff
csel w8, w8, w9, ls
ldr w10, [x0, #{curve_off}]
mul w11, w8, w8
mul x12, x11, x8
cmp w10, #1
b.eq 1f
cmp w10, #2
b.eq 2f
cmp w10, #3
b.eq 3f
cmp w10, #4
b.eq 4f
cmp w10, #5
b.eq 5f
mov w0, w12
ret
1:
mov w13, #120
cmp w8, w13
csel w13, w8, w13, lo
mov w14, #160
sub w13, w14, w13
mul x13, x12, x13
mov x14, #100
udiv x0, x13, x14
ret
2:
lsr w13, w8, #1
add w13, w13, #32
mul x13, x12, x13
mov x14, #50
udiv x0, x13, x14
ret
3:
mov x14, #6
mul x13, x12, x14
mov x14, #5
udiv x13, x13, x14
mov x14, #15
msub x13, x11, x14, x13
mov x14, #100
madd x13, x8, x14, x13
sub x0, x13, #140
ret
4:
lsl x13, x12, #2
mov x14, #5
udiv x0, x13, x14
ret
5:
add x13, x12, x12, lsl #2
lsr x0, x13, #2
ret
"""

CORE = """
stp x9, x10, [sp, #-0x30]!
stp x11, x12, [sp, #0x10]
stp x13, x14, [sp, #0x20]
and w9, w1, #0xffff
cmp w9, #0xff
mov w10, #0xff
csel w9, w9, w10, ls
cmp w9, #100
b.hi 7f
ldr w0, [x0, w9, uxtw #2]
b 9f
7:
ldr w10, [x0, #0x190]
and w10, w10, #0xffff
mul w11, w9, w9
mul x12, x11, x9
mov w13, #0x27c0
cmp w10, w13
b.eq 1f
mov w13, #0x0640
cmp w10, w13
b.eq 2f
mov w13, #0x2c14
cmp w10, w13
b.eq 3f
mov w13, #0x3500
cmp w10, w13
b.eq 4f
mov w13, #0x12d0
cmp w10, w13
b.eq 5f
mov w0, w12
b 9f
1:
mov w13, #120
cmp w9, w13
csel w13, w9, w13, lo
mov w14, #160
sub w13, w14, w13
mul x13, x12, x13
mov x14, #100
udiv x0, x13, x14
b 9f
2:
lsr w13, w9, #1
add w13, w13, #32
mul x13, x12, x13
mov x14, #50
udiv x0, x13, x14
b 9f
3:
mov x14, #6
mul x13, x12, x14
mov x14, #5
udiv x13, x13, x14
mov x14, #15
msub x13, x11, x14, x13
mov x14, #100
madd x13, x9, x14, x13
sub x0, x13, #140
b 9f
4:
lsl x13, x12, #2
mov x14, #5
udiv x0, x13, x14
b 9f
5:
add x13, x12, x12, lsl #2
lsr x0, x13, #2
9:
ldp x13, x14, [sp, #0x20]
ldp x11, x12, [sp, #0x10]
ldp x9, x10, [sp], #0x30
ret
"""

def stub(site, d, r, l, core_addr, stub_addr):
    import a64
    assert r not in (0, 1) and (l is None or l not in (0, 1))
    pre = a64.asm(f"sub sp, sp, #0x20\nstp x0, x1, [sp]\nstr x30, [sp, #0x10]\nmov x0, x{r}\n" + (f"mov w1, #0xff\n" if l is None else f"mov w1, w{l}\n"))
    code = bytearray(pre)
    code += a64.b(stub_addr + len(code), core_addr, link=True)
    if d == 0:
        post = "ldr x1, [sp, #8]\n"
    elif d == 1:
        post = "mov w1, w0\nldr x0, [sp]\n"
    else:
        post = f"mov w{d}, w0\nldp x0, x1, [sp]\n"
    code += a64.asm(post + "ldr x30, [sp, #0x10]\nadd sp, sp, #0x20\n")
    code += a64.b(stub_addr + len(code), site + 4)
    return bytes(code)
