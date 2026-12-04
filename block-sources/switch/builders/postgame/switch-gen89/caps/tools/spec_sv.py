LEVEL255 = [
    (0xe13e70, 'cmp x28, #0x100'),
    (0xe13e78, 'mov w0, #0xff'),
    (0x20f238c, 'cmp w8, #0xff'),
    (0x20f2390, 'mov w21, #0xff'),
    (0x20f28e4, 'cmp w8, #0xff'),
    (0x20f28e8, 'mov w21, #0xff'),
    (0x18e2a64, 'cmp w9, #0xfe'),
    (0x18e2a68, 'mov w9, #0xfe'),
    (0x1141bf4, 'cmp w8, #0xfe'),
    (0x1142314, 'cmp w8, #0xfe'),
    (0x18e29c0, 'cmp w8, #0xfe'),
    (0x197a5e4, 'cmp w8, #0xfe'),
]
MOVSITES = [(0xb86058, 'w19'), (0xdefa78, 'w22'), (0x18fb690, 'w19'), (0x18fb77c, 'w19'), (0x1d6f0ec, 'w20'), (0x20f27f4, 'w19')]
for x, r in MOVSITES:
    LEVEL255 += [(x, f'and w9, {r}, #0xffff'), (x + 4, 'cmp w9, #0xff'), (x + 8, 'mov w9, #0xff')]
for x, r in ((0x20f2444, 'w26'), (0x20f2978, 'w22')):
    LEVEL255 += [(x, f'and w9, {r}, #0xffff'), (x + 4, 'cmp w9, #0xff')]
CORE = [
    (0xe13e60, 8, 8, 28),
    (0xb86088, 0, 8, 9),
    (0xdefaa8, 1, 8, 9),
    (0x18fb6c0, 1, 8, 9),
    (0x18fb7ac, 1, 8, 9),
    (0x1d6f11c, 1, 8, 9),
    (0x20f2824, 0, 8, 9),
    (0x20f2470, 21, 8, 9),
    (0x20f29a4, 0, 8, 9),
    (0x18e2a94, 8, 8, 9),
    (0x137a368, 8, 8, None),
    (0x20f24f8, 8, 8, None),
    (0x20f26c4, 8, 8, None),
]
EV = [
    (0x2d3bf10, 'cmp w8, #0x5e8'),
    (0x2d3ed80, 'cmp w8, #0x5e7'),
    (0x2d3ed90, 'cmp w9, #0x5e8'),
    (0x12f7604, 'subs w8, w8, #0x5e8'),
]
def spec(game):
    return {'base': 'scarlet', 'blocks': {'LEVEL255': list(LEVEL255), 'EVTOTAL': list(EV)}, 'core': CORE}
