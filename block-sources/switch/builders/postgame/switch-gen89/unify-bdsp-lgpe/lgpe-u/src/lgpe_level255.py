# UNC Switch Let's Go Pikachu / Eevee 1.0.2: LEVEL255 block source (ExeFS code rows). UNTESTED DRAFT (is2l quant8 R8d).
# Sites were found in Let's Go Pikachu 1.0.2 main by the same rules the Sword/Shield round 6 recipe used
# (pml growth/level functions matched by masked signature from Sword; every GetLevel caller that compares with 100/99;
# the battle-side level gates). Let's Go Eevee rows are relocated from these by masked signature (caps/tools/reloc.py).
CAVE = 'CAVE'
GETLEVEL = 0x726580          # pml::pokepara GetLevel (23 callers compare with 100/99)
LEVEL255 = [
    (0x71fb70, 'and w8, w0, #0xffff'),   # GetMinExp(level) clamp: level arg may be 255
    (0x71fb74, 'cmp w8, #0xff'),
    (0x71fb78, 'mov w8, #0xff'),
    (0x73e838, 'b.ls @HERE+8'),          # growth table GetMinExp: levels 101-255 -> formula cave
    (0x73e83c, 'b @CAVE'),
    (0x73881c, 'mov w21, #0x100'),       # level-from-experience loop runs to 255
    (0x738834, 'cmp w19, #0x100'),
    (0x738858, 'and w8, w8, #0xffff'),
    (0x726668, 'cmp w8, #0xff'),         # level up by n: cap 255
    (0x72666c, 'mov w9, #0xff'),
    (0x726934, 'cmp w8, #0xff'),         # level up by 1: cap 255
    (0x726938, 'mov w8, #0xff'),
    (0x7266d8, 'mov w0, #0xff'),         # experience clamp = experience of level 255
    (0x726748, 'mov w0, #0xff'),
    (0x7267d4, 'mov w0, #0xff'),
    (0x9ccc0c, 'mov w25, #0xff'),        # party level change by n (clamp)
    (0x9ccc58, 'cmp w8, #0xff'),
    (0x9ccca0, 'cmp w8, #0xff'),
    (0xb049f8, 'cmp w23, #0xfe'),        # Rare Candy style "level < 100" gate (same site as Sword 0x13b68f8)
    (0x9e7050, 'cmp w8, #0xfe'),         # battle: add experience / level up in battle stops at 255
    (0xa087f8, 'cmp w0, #0xfe'),         # battle: experience gate (BTL_POKEPARAM value 15 = level)
]
GROW_CURVE_OFF = 8
