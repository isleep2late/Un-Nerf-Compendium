"""UNTESTED DRAFT (2026-12-03). is2l UNC blocks for Pokemon Legends: Z-A (title 0100F43008C44000), main build id
7222E13ECF6ADB3249B5DD5C57FA40B102245FCE (1.0.0 and the 1.0.1 update carry the same main). Lane R4, quant14.
Sites were found by search on the decompressed main (no symbols): the growth-row reader, its two callers' clamps,
the level-from-experience loop, level-up-by-n, the experience clamp, item/candy level checks; the EV total in the
core clamp, the "EVs full" getter, vitamins and the item-count helper. Each row checks its retail bytes."""

TITLE_ID = '0100F43008C44000'
REV = '1.0.0 / 1.0.1'

CODE = {
    'LEVEL255': [
        (0xCF60E8, 'mov w10, #0xff'),     # growth-row reader (0xCF5FD0): level index clamp 100 -> 255
        (0xCF60EC, 'cmp w9, #0xff'),
        (0x9050C4, 'cmp w19, #0xff'),     # GetMinExp(mons, form, level): clamp 100 -> 255
        (0x9050C8, 'mov w8, #0xff'),
        (0xD19FF4, 'mov w19, #0xff'),     # level from experience: loop 1..255, top result 255
        (0xD1A020, 'cmp w8, #0xff'),
        (0x70971C, 'cmp w8, #0xff'),      # experience for the next level: min(level + 1, 255)
        (0x709720, 'mov w8, #0xff'),
        (0xCFFA0C, 'mov w9, #0xff'),      # level up by n: min(level + n, 255), both paths
        (0xCFFA10, 'cmp w8, #0xff'),
        (0xCFFA90, 'mov w9, #0xff'),
        (0xCFFA94, 'cmp w8, #0xff'),
        (0xB2CF08, 'mov w2, #0xff'),      # experience clamp: the level-255 minimum
        (0x29C84D0, 'mov w2, #0xff'),     # experience to the top level (candy screen)
        (0xD1C810, 'cmp w0, #0xff'),      # level-raising items usable below 255
        (0x29C8538, 'cmp w0, #0xff'),     # candy screen: levels left = 255 - level
        (0x29C8558, 'mov w8, #0xff'),
        (0x29C9428, 'cmp w0, #0xff'),     # candy screen: "already at the top level" check
        (0x27973BC, 'cmp w0, #0xff'),     # top-level event after a level change
    ],
    'EVTOTAL': [
        (0xCFF2B0, 'subs w8, w8, #0x5e8'),  # core EV add: room left in the total 510 -> 1512
        (0x27389D0, 'cmp w8, #0x5e8'),      # "EVs full" getter (total halfword)
        (0x846920, 'cmp w8, #0x5e8'),       # summary/message pick on a full total
        (0x29C7B38, 'cmp w0, #0x5e8'),      # item check: total full or stat at 252
        (0x29C73FC, 'mov w8, #0x5e8'),      # item count: room left in the total
        (0x29C7418, 'add w8, w8, #0x5e7'),  #   rounded up: room + gain - 1
        (0xD1CA98, 'cmp w24, #0x5e8'),      # vitamins / feathers: total full
        (0xD1DAF0, 'cmp w28, #0x5e7'),
        (0xD1DB24, 'cmp w9, #0x5e9'),       #   total + gain past the limit
        (0xD1DB2C, 'cmp w8, #0x5e9'),
        (0xD1DB34, 'mov w9, #0x5e8'),       #   gain = limit - total
        (0xD1E088, 'cmp w22, #0x5e7'),
        (0xD1E0A8, 'mov w9, #0x5e8'),
    ],
}
GROW_READ = 0xCF6130                       # ldr w0, [x8, w9, uxtw #2] -> b stub (row in x8, level in w9)
ORDER = ['LEVEL255', 'EVTOTAL']
REQUIRES = {}
EXEFS_FOLDER = {b: 'is2l-unc-' + b.lower() for b in ORDER}
