#!/usr/bin/env python3
"""Lane R2-rom-g45: dump what uc_pc.py needs from an all-blocks build (venv python: needs ndspy).
usage: dump_pc.py gen4|gen5|hack4|hack5 <base rom> LIVE|POOL <out.json> [hack key]"""
import base64, json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.join(HERE, '..')
PG = os.path.join(LANE, '..')
sys.dont_write_bytecode = True
sys.path.insert(0, LANE)


def b64(x):
    return base64.b64encode(bytes(x)).decode()


def main():
    kind, base, source, out = sys.argv[1:5]
    key = sys.argv[5] if len(sys.argv) > 5 else None
    work = os.environ.get('PC_WORK') or os.path.join(LANE, kind[-1] == '4' and 'gen4' or 'gen5', 'build', 'dump')
    import pc45
    src = open(base, 'rb').read()
    if kind in ('gen4', 'hack4'):
        if kind == 'gen4':
            sys.path.insert(0, os.path.join(PG, 'w3-live45', 'gen4'))
            import live_gen4 as LV
            blocks = list(LV.B7.BLOCKS)
        else:
            sys.path.insert(0, os.path.join(PG, 'hacks-gen45-live', 'gen4'))
            import live_hack4 as LV
            blocks = LV.H.blocks_for(key) if hasattr(LV.H, 'blocks_for') else list(LV.H.BLOCKS)
        pc45.install_g4(LV, work)
        LV.R8.HERE = work
        LV.B7.HERE = work
        if hasattr(LV, 'TABLES'):
            LV.TABLES = os.path.join(work, 'tables')
        d, info = LV.build(src, blocks, key, source) if key else LV.build(src, blocks, source)
        d = bytearray(d)
        C6 = LV.B7.C6
        g = info['game']
        gj = LV.B7.GAMES[bytes(src[0x0C:0x10]).decode()][1]
        f = LV.game_facts(bytearray(src), g, gj)
        a9 = C6.load(d, 'arm9')
        A, ram = a9['data'], a9['ram']
        from g4lib import fnt_id, read_file, Narc
        trp = Narc(read_file(d, fnt_id(d, f['trp_path']))).files
        game = info['name']
        tab = (getattr(LV.lglink, 'TABLE', {}) or {}).get(gj) or (info.get('live') or {}).get('table')
    else:
        if kind == 'gen5':
            sys.path.insert(0, os.path.join(PG, 'w3-live45', 'gen5'))
            import live_gen5 as LV
            blocks = list(LV.B7.BLOCKS)
        else:
            sys.path.insert(0, os.path.join(PG, 'hacks-gen45-live', 'gen5'))
            import live_hack5 as LV
            blocks = LV.H.blocks_for(key) if hasattr(LV.H, 'blocks_for') else list(LV.H.BLOCKS)
        pc45.install_g5(LV, work)
        LV.B7.HERE = work
        d, info = LV.build(src, blocks, key, source) if key else LV.build(src, blocks, source)
        f = (info.get('live') or info.get('pc_pool'))['facts']
        rom = LV.Rom(bytearray(d))
        c = LV.C6.Caps(rom, LV.BLZ)
        A, ram = c.arm9, c.a9_ram
        trp = LV.narc_parse(rom.file(f['trp_path']))[0]
        game = info['game']
        gj = f['gj']
        tab = (info.get('live') or {}).get('table')
    if not tab:
        tab = os.path.join(PG, '..', 'rematch', 'livegen-q14', 'tables', gj + '.lgt')
    mp = A.find(bytes.fromhex('2106c0dedec00621')) - 0x1C
    lst = struct.unpack_from('<I', A, mp)[0] - ram
    start = struct.unpack_from('<I', A, mp + 8)[0] - ram
    dest, size = struct.unpack_from('<2I', A, lst)
    itcm = A[start:start + size]
    pc = pc45.pclink.CTX['pc']
    tids = [1]
    for a, b in pc['rng']:
        tids += [a, a + 1, a + 9, b]
    J = dict(game=game, kind=kind, source=source, fmt=pc['fmt'], rem=[r[:3] for r in f['rem']], read=f['read'], mt=f['mt'],
             trp_arc=f['trp'], find=pc45.LAST_PC['find'], syms={k: v for k, v in pc45.LAST_PC['syms'].items() if k.startswith(('pc_', 'lg_'))},
             edits=pc45.LAST_PC['edits'], rng=pc['rng'], data=[[[b64(x) for x in t] for t in L] for L in pc['data']],
             n_teams=pc['n_teams'], table=os.path.abspath(tab), arm9=[ram, b64(A)], itcm=[dest, b64(itcm)],
             trp={str(t): b64(trp[t]) for t in tids if t < len(trp)})
    json.dump(J, open(out, 'w'))
    print(game, source, 'dumped', out)


if __name__ == '__main__':
    main()
