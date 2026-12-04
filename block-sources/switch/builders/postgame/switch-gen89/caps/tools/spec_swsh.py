CAVE = 'CAVE'
LEVEL255 = [
    (0x764ba0, 'and w8, w0, #0xffff'),
    (0x764ba4, 'cmp w8, #0xff'),
    (0x764ba8, 'mov w8, #0xff'),
    (0x786fb8, 'b.ls @HERE+8'),
    (0x786fbc, 'b @CAVE'),
    (0x776c9c, 'mov w8, w20'),
    (0x776ca0, 'cmp w8, #0x100'),
    (0x776cac, 'mov w8, w20'),
    (0x77b238, 'cmp w8, #0xff'),
    (0x77b23c, 'mov w9, #0xff'),
    (0x77b4f4, 'cmp w8, #0xff'),
    (0x77b4f8, 'mov w8, #0xff'),
    (0x77b2a8, 'mov w0, #0xff'),
    (0x77b318, 'mov w0, #0xff'),
    (0x77b3a4, 'mov w0, #0xff'),
    (0x7bb214, 'cmp w0, #0xff'),
    (0x7bb284, 'cmp w0, #0xff'),
    (0x7bb3d0, 'cmp w0, #0xff'),
    (0x7bb430, 'mov w0, #0xff'),
    (0x7bb470, 'mov w8, #0xff'),
    (0x7e69cc, 'mov w25, #0xff'),
    (0x7e6a10, 'cmp w8, #0xff'),
    (0x7b2090, 'cmp w0, #0xff'),
    (0xf98e38, 'cmp w0, #0xff'),
    (0xf9a234, 'cmp w0, #0xff'),
    (0xf9a254, 'cmp w0, #0xff'),
    (0xf9e3e0, 'cmp w0, #0xff'),
    (0xf9f81c, 'cmp w0, #0xff'),
    (0xf9f8c8, 'cmp w0, #0xff'),
    (0x12db0c0, 'cmp w0, #0xfe'),
    (0x12db0d8, 'cmp w0, #0xff'),
    (0x12de4c8, 'cmp w0, #0xfe'),
    (0x12de52c, 'cmp w0, #0xff'),
    (0x138de2c, 'cmp w0, #0xfe'),
    (0x13b61e8, 'cmp w0, #0xff'),
    (0x13b68f8, 'cmp w23, #0xfe'),
    (0x11b6894, 'cmp w0, #0x100'),
]
EV = [
    (0x77abfc, 'subs w8, w8, #0x5e8'),
    (0x7e1884, 'cmp w8, #0x5e8'),
    (0x7e571c, 'cmp w8, #0x5e7'),
    (0x7e572c, 'cmp w9, #0x5e8'),
    (0x138af04, 'cmp w19, #0x5e7'),
    (0x13b7548, 'cmp w9, #0x5e7'),
]
for a, r in ((0x13b642c, 'w27'), (0x13b6468, 'w27'), (0x13b64a4, 'w27'), (0x13b64e0, 'w27'), (0x13b651c, 'w27'), (0x13b6574, 'w27')):
    EV.append((a, f'cmp {r}, #0x5e8'))
for a in (0x13b6cf8, 0x13b6de8, 0x13b6ed0, 0x13b6fb8, 0x13b70a0, 0x13b7178):
    EV.append((a, 'cmp w9, #0x5e8'))
for a in (0x13b6d34, 0x13b6e24, 0x13b6f0c, 0x13b6ff4, 0x13b70dc, 0x13b71b4):
    EV.append((a - 8, 'mov w11, #0x5e8'))
    EV.append((a, 'cmp w10, #0x5e8'))
GROW_GETMINEXP = 0x786fb0
GROW_CURVE_OFF = 8
def spec(game):
    import cave
    lv = list(LEVEL255) + [('CAVE', cave.GROW_CAVE.format(curve_off=GROW_CURVE_OFF))]
    return {'base': 'sword', 'blocks': {'LEVEL255': lv, 'EVTOTAL': list(EV)}}
