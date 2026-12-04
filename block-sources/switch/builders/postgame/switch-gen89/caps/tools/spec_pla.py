import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
LOOPS = [0x2b5b894, 0x2b5bba4, 0x2b5e3a4, 0x2b5e618, 0x2b5e8cc, 0x2b5eb84, 0x2b5ee3c, 0x2b5f0f4, 0x2b5f3bc, 0x2b5fba0, 0x2b5fd58, 0x2b600b0, 0x2b60158, 0x2b61974]
LEVEL255 = [
    (0x2b5fd78, 'cmp w8, #0xff'),
    (0x2b5fd7c, 'mov w9, #0xff'),
    (0x2b60178, 'cmp w8, #0xff'),
    (0x2b6017c, 'mov w8, #0xff'),
    (0xf8f0e0, 'cmp w0, #0xff'),
    (0xf8f784, 'cmp w0, #0xfe'),
    (0x10959e8, 'mov w8, #0xff'),
    (0x137110c, 'cmp w0, #0xff'),
    (0x13712f4, 'cmp w0, #0xff'),
    (0x1371350, 'cmp w0, #0xff'),
    (0x1371830, 'cmp w0, #0xff'),
    (0x137183c, 'mov w8, #0xff'),
    (0x1371960, 'cmp w0, #0xff'),
    (0x1377930, 'cmp w0, #0xff'),
    (0x1377978, 'cmp w0, #0xff'),
    (0x13779c0, 'cmp w0, #0xff'),
    (0x1377a08, 'cmp w0, #0xff'),
    (0x1377a50, 'cmp w0, #0xff'),
    (0x1377a98, 'cmp w0, #0xff'),
    (0x1378324, 'cmp w0, #0xff'),
]
CORE = [
    (0x109599c, 8, 8, None),
    (0x1096f40, 24, 8, None),
    (0x2b5feb4, 8, 8, None),
    (0x2b5ffec, 8, 8, None),
]
TAILCALLS = [
    (0x2b5258c, "ldr x0, [x8, #0x250]\nand w1, w2, #0xffff\nldp x29, x30, [sp], #0x10\n"),
]
def spec(game):
    import findloops
    img = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'nso', 'pla.bin'), 'rb').read()
    lv = findloops.loops(img, LOOPS) + list(LEVEL255)
    return {'base': 'pla', 'blocks': {'LEVEL255': lv}, 'core': CORE, 'tailcalls': TAILCALLS}
