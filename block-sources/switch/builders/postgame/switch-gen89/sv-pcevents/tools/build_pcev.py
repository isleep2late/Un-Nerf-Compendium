import os, sys, json, struct, subprocess, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
PE = os.path.dirname(HERE)
WORK = os.environ.get('SV_WORK', '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89')
Z2 = os.path.join(WORK, 'z2-live-l2')
for p in (os.path.join(Z2, 'tools'), os.path.join(Z2, 'src'), os.path.join(WORK, 'w5-live-l2', 'tools'), os.path.join(WORK, 'caps', 'tools')):
    if p not in sys.path:
        sys.path.insert(0, p)
os.environ.setdefault('IS2L_GEN_MODE', 'NATIVE')
import build_z2 as BZ
import mknso_z2 as MK
import build_core as W5

TEXT_SIZE = 0x20000
PE_STATIC = 0x47350D8
PE_MAGIC = 0x4953324C50000000
PE_REPLY_N1 = 0x504345
PE_REPLY_N2 = 0x4953
VERSION = {'scarlet': 50, 'violet': 51}
NONE, FULL, ACK, READY = 0xFFFF, 0xFFFE, 0xFFFD, 0xFFFC
BP = [0, 1, 2, 3, 0, 1, 3, 2, 0, 2, 1, 3, 0, 3, 1, 2, 0, 2, 3, 1, 0, 3, 2, 1, 1, 0, 2, 3, 1, 0, 3, 2,
      2, 0, 1, 3, 3, 0, 1, 2, 2, 0, 3, 1, 3, 0, 2, 1, 1, 2, 0, 3, 1, 3, 0, 2, 2, 1, 0, 3, 3, 1, 0, 2,
      2, 3, 0, 1, 3, 2, 0, 1, 1, 2, 3, 0, 1, 3, 2, 0, 2, 1, 3, 0, 3, 1, 2, 0, 2, 3, 1, 0, 3, 2, 1, 0,
      0, 1, 2, 3, 0, 1, 3, 2, 0, 2, 1, 3, 0, 3, 1, 2, 0, 2, 3, 1, 0, 3, 2, 1, 1, 0, 2, 3, 1, 0, 3, 2]
BPINV = [0, 1, 2, 4, 3, 5, 6, 7, 12, 18, 13, 19, 8, 10, 14, 20, 16, 22, 9, 11, 15, 21, 17, 23, 0, 1, 2, 4, 3, 5, 6, 7]
CLASSES = ['C3A4B7F869AB8A23C', 'C3A4B82869AB8A755']
MSG = dict(path='message/dat/JPN/script/ajito_honoo_010.dat', file='ajito_honoo_010', ask='ajito_honoo_010_select_05',
           got='msg_common_pokeget_01', gotfile='common_scr')


def layout():
    MK.C.TEXT_SIZE = MK.TEXT_SIZE = TEXT_SIZE
    MK.C.RO_OFF = MK.RO_OFF = TEXT_SIZE
    MK.C.DATA_OFF = MK.DATA_OFF = TEXT_SIZE + 0x1000


def table_path(game):
    return os.path.join(PE, 'data', f'{game}.pcev')


def cards(game):
    d = open(table_path(game), 'rb').read()
    assert d[:4] == b'PCEV'
    n, esz = struct.unpack_from('<HH', d, 4)
    assert esz == 8 + 0x158 and len(d) == 16 + n * esz and 0 < n <= 256
    out = []
    for i in range(n):
        row = d[16 + i * esz:16 + (i + 1) * esz]
        out.append(dict(flags=row[0], lang=row[1], card=struct.unpack_from('<H', row, 4)[0], ec=struct.unpack_from('<I', row, 8)[0],
                        species_internal=struct.unpack_from('<H', row, 16)[0]))
    return out


def species(game):
    rows = open(os.path.join(PE, 'data', f'{game}.tsv'), encoding='utf-8').read().splitlines()
    h = rows[0].split('\t')
    return [int(r.split('\t')[h.index('species_id')]) for r in rows[1:]]


def _asm_bytes(b):
    return ' '.join('"  .byte ' + ','.join(str(x) for x in b[i:i + 32]) + '\\n"' for i in range(0, len(b), 32))


def build_core(game, outdir):
    layout()
    cfg0 = BZ.cfg_header

    def cfg(g, f, out):
        cfg0(g, f, out)
        L = ['#define PE_TABLES_EXTERN 1', f'#define PE_TABLE_PATH "{table_path(g)}"', f'#define PE_STATIC 0x{PE_STATIC:x}ull',
             f'#define PE_VERSION {VERSION[g]}', f'#define PE_MAGIC 0x{PE_MAGIC:x}ull', f'#define PE_REPLY_N1 0x{PE_REPLY_N1:x}ull',
             f'#define PE_REPLY_N2 0x{PE_REPLY_N2:x}ull', '#define PE_BP_ASM ' + _asm_bytes(BP), '#define PE_BPINV_ASM ' + _asm_bytes(BPINV)]
        open(out, 'a').write('\n'.join(L) + '\n')

    def compile_blob(g, d):
        c = os.path.join(d, 'cfg.h'); o = os.path.join(d, 'blob.o'); b = os.path.join(d, 'blob.bin')
        subprocess.run(W5.CLANG + ['-I', BZ.LGDIR, '-I', os.path.join(PE, 'src'), f'-DCFG="{c}"', '-c', '-o', o,
                                   os.path.join(PE, 'src', 'live_sv_pcev.c')], check=True)
        nres = W5.resolve_in_section(o)
        secs = subprocess.run([W5.READELF, '-S', '-W', o], capture_output=True, text=True).stdout
        bad = [l for l in secs.splitlines() if any(s in l for s in ('.data', '.bss', '.rodata')) and ' 000000 ' not in l]
        und = subprocess.run([W5.NM, '-u', o], capture_output=True, text=True).stdout.split()
        syms = {}
        for l in subprocess.run([W5.NM, o], capture_output=True, text=True).stdout.splitlines():
            p = l.split()
            if len(p) == 3:
                syms[p[2]] = int(p[0], 16)
        blob = W5.RESOLVED[o]
        open(b, 'wb').write(blob)
        info = {'relocations_resolved_in_section': nres, 'data_sections': bad, 'undefined': und, 'size': len(blob),
                'dispatch': syms.get('is2l_dispatch'), 'hook': syms.get('is2l_hook'), 'lg_tab': syms.get('lg_tab'),
                'lg_generate': syms.get('lg_generate'), 'pe_tab': syms.get('pe_tab')}
        assert not und and not bad, info
        assert info['dispatch'] == 0, info
        assert MK.BLOB_OFF + len(blob) <= MK.TEXT_SIZE, info
        return blob, info

    BZ.cfg_header = cfg
    c0 = BZ.compile_blob
    BZ.compile_blob = compile_blob
    try:
        f = BZ.build(game, outdir)
    finally:
        BZ.cfg_header = cfg0
        BZ.compile_blob = c0
    d = os.path.join(outdir, game)
    rows = json.load(open(os.path.join(d, 'rows.json')))
    core = [(int(r['addr'], 16), bytes.fromhex(r['patched'])) for r in rows['core']]
    hooks = [(int(r['addr'], 16), bytes.fromhex(r['patched'])) for b in rows['hooks'].values() for r in b]
    return dict(subsdk9=open(os.path.join(d, 'subsdk9'), 'rb').read(), core=core, hooks=hooks, facts=f, dir=d)


def reply_map(n):
    lua = os.path.join(WORK, 'tools', 'lua-5.4.7', 'lua')
    codes = list(range(n)) + [READY, ACK, FULL, NONE]
    src = 'for _, c in ipairs({%s}) do math.randomseed(%d + c, %d) print(c, math.random(0, 0xFFFFFFFF)) end' % (
        ','.join(map(str, codes)), PE_REPLY_N1, PE_REPLY_N2)
    out = subprocess.run([lua, '-e', src], capture_output=True, text=True, check=True).stdout.split()
    m = {int(out[i + 1]): int(out[i]) for i in range(0, len(out), 2)}
    assert len(m) == len(codes)
    return m


def lua_hook(game, msg=None):
    msg = msg or MSG
    n = len(cards(game))
    sp = species(game)
    assert len(sp) == n
    rm = reply_map(n)
    L = ['do', '  local PN = %d' % n, '  local PSP = {%s}' % ', '.join(map(str, sp)), '  local PRES = {']
    for v, c in sorted(rm.items()):
        L.append('    [%d] = %d,' % (v, c))
    L += ['  }',
          '  local function pwork(name)',
          '    local wk = C10578806AC30DCA3',
          '    local wc = wk and wk.S971699EB064C6350',
          '    if wc == nil or wc.h == nil or wc.h[name] == nil then',
          '      return 0',
          '    end',
          '    return wc.h[name]',
          '  end',
          '  local function psend(m, op, w, v)',
          '    m.randomseed(%d, (op << 48) | (w << 32) | (v & 0xFFFFFFFF))' % PE_MAGIC,
          '    return PRES[m.random(0, 0xFFFFFFFF)]',
          '  end',
          '  local function ptalk(m, keep)',
          '    for w = 0, (PN - 1) // 32 do',
          '      local v = (pwork("WEVT_IS2L_PCEV_" .. (2 * w)) & 0xFFFF) | ((pwork("WEVT_IS2L_PCEV_" .. (2 * w + 1)) & 0xFFFF) << 16)',
          '      if psend(m, 1, w, v) ~= %d then' % ACK,
          '        return',
          '      end',
          '    end',
          '    if psend(m, 3, 0, 0) ~= %d then' % READY,
          '      return',
          '    end',
          '    local mc = C9B54BC04DD492B6D',
          '    if mc == nil then',
          '      return',
          '    end',
          '    mc.S12FD376DC11712C8("%s")' % msg['path']]
    if msg.get('ask'):
        L += ['    if not mc.S7EE10575FE8DA205("", "%s", "%s", 3) then' % (msg['ask'], msg['file']),
              '      mc.SEC5605D9D6B5E309("%s")' % msg['path'],
              '      return',
              '    end']
    L += ['    local c = psend(m, 2, 0, keep)',
          '    if c ~= nil and c < PN then',
          '      local name = "WEVT_IS2L_PCEV_" .. (c // 16)',
          '      local set = c37452BA0',
          '      if set ~= nil and set.f8A7498B1 ~= nil then',
          '        set.f8A7498B1(name, pwork(name) | (1 << (c % 16)))',
          '      end',
          '      mc.S9805E01B1172F70B(1, PSP[c + 1])',
          '      mc.S6BD3B70E1664C014("%s", "%s", true, false)' % (msg['got'], msg['gotfile']),
          '      mc.S7C91080775560DF8()',
          '    end',
          '    mc.SEC5605D9D6B5E309("%s")' % msg['path'],
          '  end',
          '  local function poffer()',
          '    local m = math',
          '    if m == nil or m.random == nil or m.randomseed == nil then',
          '      return',
          '    end',
          '    local keep = m.random(0, 0x7FFFFFFF)',
          '    ptalk(m, keep)',
          '    m.randomseed(keep, keep ~ 0x2545F491)',
          '  end',
          '  local function pwrap(cls)',
          '    local proto = cls and cls.prototype',
          '    local orig = proto and proto.FD8D5F3745B4B5174',
          '    if orig == nil then',
          '      return',
          '    end',
          '    proto.FD8D5F3745B4B5174 = function(self, ...)',
          '      orig(self, ...)',
          '      poffer()',
          '    end',
          '  end']
    for c in CLASSES:
        L.append('  pwrap(%s)' % c)
    L.append('end')
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    out = sys.argv[1]
    for g in sys.argv[2:] or ['scarlet', 'violet']:
        r = build_core(g, out)
        open(os.path.join(r['dir'], 'pcev_hook.lua'), 'w').write(lua_hook(g))
        print(g, 'subsdk9', hashlib.sha1(r['subsdk9']).hexdigest(), len(r['subsdk9']), 'core rows', len(r['core']), 'cards', len(cards(g)))
