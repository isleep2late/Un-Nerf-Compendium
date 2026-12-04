#!/usr/bin/env python3
"""build_core.py <outdir> [game...] - build the LIVE core for each game (lane W5-switch-native). UNTESTED DRAFT.

Per game it writes into <outdir>/<game>/:
  subsdk9                the module (blob = live_switch.c + livegen.c + the game's table), uncompressed NSO
  blob.bin, blob.o       the clang object and its .text (must carry 0 relocations, no data sections)
  cfg.h                  the generated per-game config
  rows.json              every main patch row: core (common + stubs), LIVE hook sites per block, REMATCH id clamp
  facts.json             resolved addresses (hook sites, original BL targets, RNG source, placement)
Nothing outside <outdir> is written. Read-only inputs: the extracted mains, rematch/livegen (tables, livegen.c)."""
import os, sys, json, struct, hashlib, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_cfg as C

MC = '/usr/lib/llvm-18/bin/llvm-mc'
CLANG = ['clang', '--target=aarch64-none-elf', '-mcmodel=tiny', '-mgeneral-regs-only', '-fno-vectorize',
         '-fno-slp-vectorize', '-std=gnu99', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib', '-fno-jump-tables',
         '-fno-common', '-fPIC', '-fno-function-sections', '-fno-data-sections', '-fno-asynchronous-unwind-tables',
         '-fno-unwind-tables', '-fno-stack-protector', '-Wall', '-Wextra', '-Wno-unused-function']
OBJCOPY = '/usr/lib/llvm-18/bin/llvm-objcopy'
READELF = '/usr/lib/llvm-18/bin/llvm-readelf'
NM = '/usr/lib/llvm-18/bin/llvm-nm'


def asm(text):
    with tempfile.TemporaryDirectory() as d:
        o = os.path.join(d, 'a.o'); bn = os.path.join(d, 'a.bin')
        r = subprocess.run([MC, '-triple=aarch64', '-filetype=obj', '-o', o], input=text, capture_output=True, text=True)
        if r.returncode or 'error' in r.stderr: raise SystemExit('asm error: ' + r.stderr + '\n' + text)
        rel = subprocess.run([READELF, '-r', o], capture_output=True, text=True).stdout
        assert 'R_AARCH64' not in rel, rel
        subprocess.run([OBJCOPY, '-O', 'binary', '--only-section=.text', o, bn], check=True)
        return open(bn, 'rb').read()

def enc_b(src, dst, link=False):
    off = (dst - src) >> 2; assert -(1 << 25) <= off < (1 << 25) and (dst - src) % 4 == 0
    return (0x94000000 if link else 0x14000000) | (off & 0x3FFFFFF)

def enc_adrp(src, dst, rd):
    d = (dst >> 12) - (src >> 12); assert -(1 << 20) <= d < (1 << 20)
    return 0x90000000 | ((d & 3) << 29) | (((d >> 2) & 0x7FFFF) << 5) | rd

def enc_add_lo12(rd, rn, lo):
    assert 0 <= lo < 4096
    return 0x91000000 | (lo << 10) | (rn << 5) | rd


def resolve(game):
    g = C.GAMES[game]
    img, te, bid = C.load(game)
    ref = g['ref']
    if ref is None:
        R = C.REF[game]
        hooks = [(n, a) for n, a in R['hooks']]
        clamp = R.get('clamp')
        rng = dict(R['rng'])
        place = dict(R['place'])
        kum = R.get('kumite')
    else:
        R = C.REF[ref]
        rimg, rte, _ = C.load(ref)
        def mv(a):
            if g['fam'] == 'bdsp':
                return bdsp_move(ref, game, a, rimg, img)
            na = C.RELOC.find(rimg, rte, img, te, a)
            assert isinstance(na, int), (game, hex(a), na)
            return na
        hooks = [(n, mv(a)) for n, a in R['hooks']]
        clamp = (mv(R['clamp'][0]), R['clamp'][1]) if R.get('clamp') else None
        rng = {k: mv(v) for k, v in R['rng'].items()}
        kum = R.get('kumite')
        if game == 'shield':
            place = dict(C.SHIELD_PLACE)
            # the common routine overwrites a routine nothing references: it must be the same routine as Sword's
            assert img[place['common']:place['common_max']] == rimg[place['common']:place['common_max']], 'shield dead fn moved'
        else:
            place = dict(R['place'])
    f = {'game': game, 'build_id': bid.hex().upper(), 'text_end': te,
         'mod0': struct.unpack_from('<I', img, 4)[0]}
    f['main_modobj'] = f['mod0'] + struct.unpack_from('<i', img, f['mod0'] + 0x18)[0]
    f['hooks'] = [{'name': n, 'site': a, 'target': C.bl_target(img, a)} for n, a in hooks]
    if game != 'sword' and ref:
        for h, rh in zip(f['hooks'], C.REF[ref]['hooks']):
            pass
    if clamp:
        w = struct.unpack_from('<I', img, clamp[0])[0]
        exp = asm(clamp[1] + '\n')
        assert struct.pack('<I', w) == exp, (game, 'clamp', hex(clamp[0]), hex(w))
        f['clamp'] = {'site': clamp[0], 'retail': clamp[1]}
    if 'fn' in rng:
        fn = rng['fn']
        # ldr w9,[x1,#8]; cbz; adrp x8,P; ldr x8,[x8,#lo]; ldr x8,[x8]; ldr x8,[x8,#OFF]
        ws = struct.unpack_from('<6I', img, fn)
        a = ws[2]; assert a & 0x9F00001F == 0x90000008, hex(a)
        imm = ((a >> 29) & 3) | (((a >> 5) & 0x7FFFF) << 2)
        if imm & 0x100000: imm -= 0x200000
        page = ((fn + 8) & ~0xFFF) + (imm << 12)
        l1 = ws[3]; assert l1 & 0xFFC003FF == 0xF9400108, hex(l1)
        got = page + ((l1 >> 10) & 0xFFF) * 8
        assert ws[4] == 0xF9400108, hex(ws[4])
        l3 = ws[5]; assert l3 & 0xFFC003FF == 0xF9400108, hex(l3)
        f['rng'] = {'kind': 'xoroshiro', 'fn': fn, 'got': got, 'off': ((l3 >> 10) & 0xFFF) * 8}
        # the step itself (xoroshiro128+: s0+s1, rotl 24 / shl 16 / rotl 37) is checked in the relocated function
        body = img[fn:fn + 0x100]
        for word in (0xCA0D018E, 0x8B0D018A):   # eor x14,x12,x13 ; add x10,x12,x13
            assert struct.pack('<I', word) in body, (game, 'rng body', hex(word))
    else:
        f['rng'] = {'kind': 'call', 'fn': rng['call']}
    f['kumite'] = kum
    f['place'] = place
    for k in ('common',) + tuple(['stubs']):
        pass
    return img, f


def bdsp_move(ref, game, a, rimg, img):
    """BD -> SP by IL2CPP method + offset (bdsp-q8 il2cpp/<game>/script.json)."""
    def meth(gm):
        m = json.load(open(os.path.join(C.SG, 'bdsp-q8', 'il2cpp', gm, 'script.json')))['ScriptMethod']
        return sorted({(x['Address'], x['Name'] + '|' + x['Signature']) for x in m})
    import bisect
    rb = meth(ref); gb = {n: ad for ad, n in meth(game)}
    i = bisect.bisect_right([x[0] for x in rb], a) - 1
    base, name = rb[i]
    na = gb[name] + (a - base)
    # every non-PC-relative word of the method up to the site must match
    for o in range(0, a - base + 4, 4):
        w1 = struct.unpack_from('<I', rimg, base + o)[0]; w2 = struct.unpack_from('<I', img, gb[name] + o)[0]
        if (w1 >> 26) in (0x05, 0x25) or (w1 & 0x9F000000) == 0x90000000 or (w1 & 0x3B000000) == 0x39000000:
            continue
        assert w1 == w2, (game, name, hex(o), hex(w1), hex(w2))
    return na


def cfg_header(game, f, out):
    g = C.GAMES[game]
    keys, th = C.leaders_themes(game)
    per = C.N_TIERS * C.N_TEAMS
    L = [f'/* generated by build_core.py for {game} (build id {f["build_id"]}) */',
         f'#define DATA_OFF 0x{C.DATA_OFF:x}', f'#define DISPATCH_OFF_S "{C.BLOB_OFF}"',
         f'#define TABLE_PATH "{C.LGDIR}/tables/{g["table"]}.lgt"',
         f'#define RM_FIRST {g["rm_first"]}', f'#define RM_PER_LEADER {per}',
         f'#define RM_LAST {g["rm_first"] + per * len(keys) - 1}',
         '/* leaders: ' + ' '.join(keys) + ' */',
         'extern const u8 rm_theme[] __attribute__((visibility("hidden")));',
         '#define RM_THEME_ASM "rm_theme:\\n  .byte ' + ', '.join(str(t) for t in th) + '\\n"']
    for i, h in enumerate(f['hooks']):
        L.append(f'#define H_{h["name"]} {i}')
    L.append('#define FTAB_ASM ' + ' '.join(f'"  .word 0x{h["target"]:x}\\n"' for h in f['hooks']))
    if f['rng']['kind'] == 'xoroshiro':
        L += [f'#define RNG_XORO_GOT 0x{f["rng"]["got"]:x}', f'#define RNG_XORO_OFF 0x{f["rng"]["off"]:x}']
    else:
        L += [f'#define RNG_CALL 0x{f["rng"]["fn"]:x}']
    if f['kumite']:
        k = f['kumite']
        L += [f'#define KUMITE_ROOT 0x{k["root"]:x}', f'#define KUMITE_POOL_B 0x{k["pool_b"]:x}',
              f'#define KUMITE_POOL_E 0x{k["pool_e"]:x}', f'#define KUMITE_CURSOR 0x{k["cursor"]:x}']
    L.append(f'#define HOOKS "{os.path.join(C.W, "src", "hooks_" + g["fam"] + ".h")}"')
    open(out, 'w').write('\n'.join(L) + '\n')
    return keys, th


RESOLVED = {}
def resolve_in_section(o):
    """Resolve the object's PC-relative relocations whose symbol is defined in .text itself (the blob is one
    section, so these are fixed distances). Any other relocation kind, or a symbol outside .text, stops the build:
    the shipped blob carries no relocations and loads at any address."""
    from elftools.elf.elffile import ELFFile
    with open(o, 'rb') as fh:
        e = ELFFile(fh)
        rs = e.get_section_by_name('.rela.text')
        texts = [i for i, sc in enumerate(e.iter_sections()) if sc.name == '.text']
        assert len(texts) == 1, ('more than one .text section', texts)
        ti = texts[0]; text = e.get_section(ti)
        data = bytearray(text.data())
        symtab = e.get_section_by_name('.symtab')
        n = 0
        for r in (rs.iter_relocations() if rs else []):
            sym = symtab.get_symbol(r['r_info_sym'])
            assert sym['st_shndx'] == ti, ('relocation against a symbol outside .text', sym.name)
            S = sym['st_value'] + r['r_addend']; P = r['r_offset']
            w = struct.unpack_from('<I', data, P)[0]; t = r['r_info_type']
            d = S - P
            if t in (282, 283):          # JUMP26, CALL26
                assert d % 4 == 0 and -(1 << 27) <= d < (1 << 27); w = (w & 0xFC000000) | ((d >> 2) & 0x3FFFFFF)
            elif t == 274:               # ADR_PREL_LO21
                assert -(1 << 20) <= d < (1 << 20); w = (w & 0x9F00001F) | ((d & 3) << 29) | (((d >> 2) & 0x7FFFF) << 5)
            elif t in (280, 273):        # CONDBR19, LD_PREL_LO19
                assert d % 4 == 0; w = (w & 0xFF00001F) | (((d >> 2) & 0x7FFFF) << 5)
            else:
                raise SystemExit(f'unsupported relocation type {t} at 0x{P:x} ({sym.name})')
            struct.pack_into('<I', data, P, w); n += 1
        RESOLVED[o] = bytes(data)
        return n

def compile_blob(game, d):
    cfg = os.path.join(d, 'cfg.h'); o = os.path.join(d, 'blob.o'); b = os.path.join(d, 'blob.bin')
    # cfg.h must come after the TXT macro: live_switch.c includes CFG after its typedefs
    subprocess.run(CLANG + ['-I', C.LGDIR, f'-DCFG="{cfg}"', '-c', '-o', o, os.path.join(C.W, 'src', 'live_switch.c')],
                   check=True)
    nres = resolve_in_section(o)
    rel = subprocess.run([READELF, '-r', o], capture_output=True, text=True).stdout
    nrel = rel.count('R_AARCH64')
    secs = subprocess.run([READELF, '-S', '-W', o], capture_output=True, text=True).stdout
    bad = [l for l in secs.splitlines() if any(s in l for s in ('.data', '.bss', '.rodata')) and ' 000000 ' not in l]
    und = subprocess.run([NM, '-u', o], capture_output=True, text=True).stdout.split()
    syms = {}
    for l in subprocess.run([NM, o], capture_output=True, text=True).stdout.splitlines():
        p = l.split()
        if len(p) == 3: syms[p[2]] = int(p[0], 16)
    blob = RESOLVED[o]
    open(b, 'wb').write(blob)
    info = {'relocations_resolved_in_section': nres, 'relocations': 0, 'data_sections': bad, 'undefined': und, 'size': len(blob),
            'dispatch': syms.get('is2l_dispatch'), 'ftab': syms.get('is2l_ftab'), 'hook': syms.get('is2l_hook'),
            'lg_tab': syms.get('lg_tab'), 'lg_generate': syms.get('lg_generate')}
    assert not und and not bad, info
    assert info['dispatch'] == 0, info
    assert C.BLOB_OFF + len(blob) <= C.TEXT_SIZE, info
    return blob, info


def main_rows(game, img, f, ninfo):
    """core rows (common + stubs), per-block hook rows, the REMATCH clamp row."""
    P = f['place']; hooks = f['hooks']
    common = P['common']
    stubs = P['stubs']
    stub_at = []
    if len(stubs) == 1:
        common = stubs[0] + 8 * len(hooks)   # stubs first, common after them
        stub_at = [stubs[0] + 8 * i for i in range(len(hooks))]
    else:
        stub_at = stubs[:len(hooks)]; assert len(stub_at) == len(hooks)
    # common
    lines = []
    A = common
    def at(k): return A + 4 * k
    seq = []  # (kind, value)
    seq.append(('asm', 'stp x0, x1, [sp, #-16]!'))
    seq.append(('raw', None, lambda pc: enc_adrp(pc, f['main_modobj'], 0)))
    seq.append(('raw', None, lambda pc: enc_add_lo12(0, 0, f['main_modobj'] & 0xFFF)))
    seq.append(('asm', 'mov x16, x0'))
    seq.append(('asm', 'L: ldr x16, [x16]'))
    seq.append(('asm', 'sub x1, x16, x0'))
    seq.append(('asm', 'cbz x1, NF'))
    seq.append(('asm', 'ldr x1, [x16, #0x20]'))
    seq.append(('asm', f'add x1, x1, #{C.DATA_OFF >> 12}, lsl #12'))
    seq.append(('asm', 'sub x1, x1, x16'))
    seq.append(('asm', 'cbnz x1, L'))
    seq.append(('asm', 'ldr x16, [x16, #0x20]'))
    seq.append(('raw', None, lambda pc: enc_adrp(pc, 0, 0)))          # x0 = main base (page 0 of main)
    seq.append(('asm', f'add x16, x16, #{C.BLOB_OFF + ninfo["dispatch"]}'))
    seq.append(('asm', 'br x16'))
    seq.append(('asm', 'NF: ldp x0, x1, [sp], #16'))
    seq.append(('asm', 'adr x16, FT'))
    seq.append(('asm', 'add x16, x16, w17, uxtw #2'))
    seq.append(('asm', 'br x16'))
    for i, h in enumerate(hooks):
        seq.append(('raw', 'FT' if i == 0 else None, (lambda t: (lambda pc: enc_b(pc, t)))(h['target'])))
    src = []
    for k, s in enumerate(seq):
        pc = at(k)
        if s[0] == 'asm':
            src.append(s[1])
        else:
            lab = (s[1] + ': ') if s[1] else ''
            src.append(f'{lab}.inst 0x{s[2](pc):08x}')
    code = asm('\n'.join(src) + '\n')
    assert len(code) == 4 * len(seq)
    rows_core = []
    if 'common_max' in P:
        assert common + len(code) <= P['common_max'], ('common too big', len(code))
    rows_core.append({'addr': common, 'data': code.hex(), 'what': 'is2l LIVE common: find the is2l subsdk9 module in '
                      "rtld's module list and enter its dispatcher; without the module, run the original call"})
    for i, a in enumerate(stub_at):
        st = asm(f'movz w17, #{i}\n') + struct.pack('<I', enc_b(a + 4, common))
        rows_core.append({'addr': a, 'data': st.hex(), 'what': f'is2l LIVE stub {i} ({hooks[i]["name"]}): w17 = {i}, b common'})
    # the core rows must land on zero bytes (padding) or on the unreferenced routine (Shield)
    for r in rows_core:
        a, n = r['addr'], len(bytes.fromhex(r['data']))
        cur = img[a:a + n]
        if a >= f['text_end']:
            assert cur == bytes(n), (game, 'padding not free', hex(a))
            assert a + n <= ((f['text_end'] + 0xFFF) & ~0xFFF), (game, 'past the text page', hex(a))
        else:
            assert game == 'shield' and P['common'] <= a < P['common_max'], (game, hex(a))
        r['retail'] = cur.hex()
    hook_rows = {}
    for i, h in enumerate(hooks):
        blk = 'REMATCH' if h['name'] == 'REMATCH' else 'FACILITYHACKMONS'
        w = struct.pack('<I', enc_b(h['site'], stub_at[i], True))
        hook_rows.setdefault(blk, []).append({'addr': h['site'], 'data': w.hex(), 'retail': img[h['site']:h['site'] + 4].hex(),
                                               'what': f'is2l LIVE hook {i} ({h["name"]}): bl stub {i} (retail bl 0x{h["target"]:x})'})
    clamp_rows = []
    if 'clamp' in f:
        last = C.GAMES[game]['rm_first'] + C.N_TIERS * C.N_TEAMS * len(C.leaders_themes(game)[0]) - 1
        new = asm(f'cmp w0, #{last}\n')
        clamp_rows.append({'addr': f['clamp']['site'], 'data': new.hex(), 'retail': img[f['clamp']['site']:f['clamp']['site'] + 4].hex(),
                           'what': f'trainer id clamp: ids up to {last} load their own trainer_data/trainer_poke files '
                                   f'(retail: {f["clamp"]["retail"]}, ids past the retail range fell back to trainer 1)'})
    f['common_at'] = common; f['stubs_at'] = stub_at
    return rows_core, hook_rows, clamp_rows


def build(game, outdir):
    d = os.path.join(outdir, game); os.makedirs(d, exist_ok=True)
    img, f = resolve(game)
    keys, th = cfg_header(game, f, os.path.join(d, 'cfg.h'))
    blob, info = compile_blob(game, d)
    import mknso
    nsob, minfo = mknso.build(blob, game)
    open(os.path.join(d, 'subsdk9'), 'wb').write(nsob)
    core, hooks, clamp = main_rows(game, img, f, info)
    f['blob'] = info; f['module'] = minfo; f['leaders'] = keys; f['themes'] = th
    f['subsdk9_sha1'] = hashlib.sha1(nsob).hexdigest()
    json.dump({'core': core, 'hooks': hooks, 'clamp': clamp}, open(os.path.join(d, 'rows.json'), 'w'), indent=1)
    json.dump(f, open(os.path.join(d, 'facts.json'), 'w'), indent=1, default=lambda x: hex(x) if isinstance(x, int) else str(x))
    print(game, 'blob', info['size'], 'B, module sha1', f['subsdk9_sha1'], 'hooks', [(h['name'], hex(h['site']), hex(h['target'])) for h in f['hooks']],
          'common', hex(f['common_at']), 'stubs', [hex(x) for x in f['stubs_at']], 'rng', {k: (hex(v) if isinstance(v, int) else v) for k, v in f['rng'].items()})
    return f


if __name__ == '__main__':
    out = sys.argv[1]
    for g in (sys.argv[2:] or list(C.GAMES)):
        build(g, out)
