# UNC Switch Gen 8 source, round 8: Sword / Shield 1.3.1, FACILITY255 and FACILITYHACKMONS extended to
# Restricted Sparring (Isle of Armor, Master Dojo) and to the player's own team in the Battle Tower.
# Both blocks stay switchable in ../build_q8.sh (one BLOCKS+= line each). Round 7 parts are reused unchanged
# from ../../q7blocks/src/swsh_blocks.py; this file only adds to them.
# ---------------------------------------------------------------- editable table
FACILITY_LEVEL = 0xFF        # level both sides get in the solo facilities (needs LEVEL255)
PLAYER_FLAT_MODE = 4         # regulation level mode written for the player's team: 4 = every Pokemon set to FACILITY_LEVEL
KUMITE_POOL_OFFSET = 150     # Restricted Sparring takes hackmons sets from a different part of the pool than the Tower
CAVE = 0x1900FC0             # free zero padding after main .text (LEVEL255 uses 0x1900E50.., Shield 0x1900EE0..)
# ----------------------------------------------------------------
import os, sys, json, struct
HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(W, 'q7blocks', 'src'))
sys.path.insert(0, os.path.join(W, 'caps', 'tools'))
import swsh_blocks as R7
import a64

# Sword 1.3.1 sites (Shield by signature relocation). Found statically, see the lane report.
FLATTEN = 0x8FD300           # regulation flatten of a party (levels per regulation level + mode); shared with link battles
SITES = {
    # Restricted Sparring opponent builder (native SetupKumitePokemon -> 0xF8F3D0): level written as a constant
    'kumite_opp_level': (0xF8F59C, '48068052', 'mov w8, #0x32'),
    # Restricted Sparring: flatten of the player's team with the kumite_<type>.bin regulation (level 50, mode 4)
    'kumite_player_flatten': (0xF8D568, None, 'bl #0x8fd300'),
    # Battle Tower team registration (native CallRegisterBattleTowerPokeParty -> ... -> 0x9014F0): flatten of the
    # player's team with regulation_preset_core_2/5 (level 50, mode 3 = higher levels scaled down)
    'tower_player_flatten': (0x9015D4, None, 'bl #0x8fd300'),
}
CAVE_ASM = f"""
ldr x9, [x0, #0x10]
cbz x9, 1f
ldr x9, [x9, #0x180]
cbz x9, 1f
mov w10, #0x234b
mov w11, #{FACILITY_LEVEL}
strb w11, [x9, x10]
mov w11, #{PLAYER_FLAT_MODE}
add x10, x10, #1
strb w11, [x9, x10]
1:
"""  # x0 = flattener, [x0+0x10] = regulation, [reg+0x180] = data (file at +0x60): level 0x22EB+0x60, mode +1


def _site(game, img, segs, simg, ssegs, a):
    import reloc
    if game == 'sword':
        return a
    na = reloc.find(simg, ssegs[0][1], img, segs[0][1], a)
    assert isinstance(na, int), (game, hex(a), na)
    return na


def q8_f255_rows(game, img, segs, simg=None, ssegs=None):
    if simg is None:
        simg, ssegs = img, segs
    rows = []
    a = _site(game, img, segs, simg, ssegs, SITES['kumite_opp_level'][0])
    assert bytes(img[a:a + 4]).hex() == '48068052', (game, hex(a))
    rows.append({'addr': hex(a), 'asm': f'mov w8, #0x{FACILITY_LEVEL:x} (Restricted Sparring opponent level, retail mov w8, #0x32)',
                 'retail': '48068052', 'patched': a64.asm(f'mov w8, #{FACILITY_LEVEL}').hex()})
    flat = _site(game, img, segs, simg, ssegs, FLATTEN)
    assert bytes(img[flat:flat + 4]).hex() == bytes(simg[FLATTEN:FLATTEN + 4]).hex()
    assert all(b == 0 for b in img[CAVE:CAVE + 0x40]), (game, 'cave not free')
    assert CAVE >= segs[0][1], (game, 'cave inside .text')
    code = a64.asm(CAVE_ASM) + a64.b(CAVE + len(a64.asm(CAVE_ASM)), flat)
    assert len(code) <= 0x40
    for k in ('kumite_player_flatten', 'tower_player_flatten'):
        s = _site(game, img, segs, simg, ssegs, SITES[k][0])
        ret = bytes(img[s:s + 4]); assert ret == a64.b(s, flat, True), (game, k, hex(s))
        rows.append({'addr': hex(s), 'asm': f'bl #0x{CAVE:x} (is2l cave: player team level {FACILITY_LEVEL}, then the retail flatten; '
                     + ('Restricted Sparring' if k.startswith('kumite') else 'Battle Tower') + ')',
                     'retail': ret.hex(), 'patched': a64.b(s, CAVE, True).hex()})
    rows.append({'addr': hex(CAVE), 'asm': 'is2l cave: set the regulation level byte to %d and mode %d, then b #0x%x (flatten)' % (FACILITY_LEVEL, PLAYER_FLAT_MODE, flat),
                 'retail': bytes(img[CAVE:CAVE + len(code)]).hex(), 'patched': code.hex()})
    return rows


_r7_f255 = R7.f255_rows
def f255_rows(game, img, segs, simg=None, ssegs=None):
    return _r7_f255(game, img, segs, simg, ssegs) + q8_f255_rows(game, img, segs, simg, ssegs)


# ---------------------------------------------------------------- FACILITYHACKMONS: Restricted Sparring pool
KUMITE_FB = 'romfs/bin/appli/kumite/bin/fb_pokemon.bin'

def _types(ext):
    d = open(os.path.join(ext, 'romfs', 'bin', 'pml', 'personal', 'personal_total.bin'), 'rb').read()
    return lambda s: {d[s * 0xB0 + 6], d[s * 0xB0 + 7]}

def kumite_tables(d):
    u32 = lambda o: struct.unpack_from('<I', d, o)[0]
    i32 = lambda o: struct.unpack_from('<i', d, o)[0]
    u16 = lambda o: struct.unpack_from('<H', d, o)[0]
    def tab(t):
        vt = t - i32(t); n = u16(vt)
        return {k: u16(vt + 4 + 2 * k) for k in range((n - 4) // 2) if u16(vt + 4 + 2 * k)}
    def sub(t, fo):
        x = t + fo; return x + u32(x)
    root = u32(0); v = root + tab(root)[0]; v = v + u32(v); n = u32(v); v += 4
    out = []
    for e in range(n):
        w = v + 4 * e; w = w + u32(w); t = sub(w, tab(w)[0]); f = tab(t)
        m = {'t': t, 'f': f}
        for k, name in ((0, 'ev'), (3, 'iv'), (9, 'mv')):
            s = sub(t, f[k]); m[name] = (s, tab(s))
        out.append(m)
    return out

def kumite_hackmons(game, ext):
    """In-place edit of fb_pokemon.bin (layout and vtables unchanged): species, form 0, item, nature (when the
    entry stores one), 4 moves, IVs 31; each entry takes a pool set sharing a type with the retail species, so the
    per-type draw keeps working. EVs keep the retail two 252 stats (only two EV fields exist per entry)."""
    src = os.path.join(ext, 'romfs', 'bin', 'appli', 'kumite', 'bin', 'fb_pokemon.bin')
    d = bytearray(open(src, 'rb').read())
    pool = R7.facility_pool(game)['pool']
    ty = _types(ext)
    mons = kumite_tables(d)
    assert len({m['t'] for m in mons}) == len(mons) and len({m['mv'][0] for m in mons}) == len(mons)
    used = {}
    log = []
    for i, m in enumerate(mons):
        t, f = m['t'], m['f']
        sp = struct.unpack_from('<I', d, t + f[5])[0]
        want = ty(sp)
        cand = [j for j in range(len(pool)) if want & {x['id'] for x in pool[j]['types']}] or list(range(len(pool)))
        k = used.get(frozenset(want), 0); used[frozenset(want)] = k + 1
        p = pool[cand[(KUMITE_POOL_OFFSET + i + k * 7) % len(cand)]]
        struct.pack_into('<I', d, t + f[5], p['species']['id'])
        if 1 in f: struct.pack_into('<I', d, t + f[1], 0)
        struct.pack_into('<I', d, t + f[4], (p['item'] or {}).get('id', 0))
        if 6 in f: struct.pack_into('<I', d, t + f[6], p['nature']['id'])
        mv = [x['id'] for x in p['moves']] + [0] * 4
        s, sf = m['mv']
        for k2 in range(4): struct.pack_into('<I', d, s + sf[k2], mv[k2])
        s, sf = m['iv']
        for k2 in range(6): struct.pack_into('<I', d, s + sf[k2], 31)
        log.append({'entry': i, 'retail_species': sp, 'species': p['species']['id'], 'pool_index': p['pool_index'],
                    'nature_written': 6 in f})
    return bytes(d), log


_r7_fac = R7.facility_files
def facility_files(game, ext, tool, hackmons):
    out = _r7_fac(game, ext, tool, hackmons)
    if hackmons:
        out[KUMITE_FB] = kumite_hackmons(game, ext)[0]
    return out


def install():
    R7.f255_rows = f255_rows
    R7.facility_files = facility_files
